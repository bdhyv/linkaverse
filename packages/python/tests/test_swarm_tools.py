"""Tests for the deterministic swarm pre-filter and dual-worker adjudicator."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prefilter = _load_module("prefilter", REPO_ROOT / "tools/swarm/prefilter.py")
adjudicate = _load_module("adjudicate", REPO_ROOT / "tools/swarm/adjudicate.py")
apply = _load_module("apply_consensus", REPO_ROOT / "tools/swarm/apply_consensus.py")


class TestSwarmTools(unittest.TestCase):
    def test_prefilter_flags_only_divergent_subset(self) -> None:
        eng = json.loads((REPO_ROOT / "data/compiled/schemes/eng.json").read_text())
        org = json.loads((REPO_ROOT / "data/compiled/schemes/org.json").read_text())
        report = prefilter.prefilter_structure(eng, org)
        # Expect most chapters to clear mechanically and ~15-25% to be flagged
        self.assertGreater(report["mechanicalCount"], 900)
        self.assertLess(report["flaggedPercent"], 30.0)
        flagged_pairs = {(c["book"], c["chapter"]) for c in report["flaggedChapters"]}
        self.assertIn(("MAL", 4), flagged_pairs)
        self.assertIn(("PSA", 51), flagged_pairs)
        self.assertIn(("2CO", 13), flagged_pairs)

    def test_adjudicate_consensus(self) -> None:
        worker = {
            "alignments": [
                {"source": "MAL 4:1", "targets": ["MAL 3:19"], "kind": "renumbered"},
                {"source": "MAL 4:2", "targets": ["MAL 3:20"], "kind": "renumbered"},
            ]
        }
        res = adjudicate.adjudicate(
            worker,
            worker,
            expected_target_verses=["MAL 4:1", "MAL 4:2"],
            valid_anchor_verses=["MAL 3:19", "MAL 3:20"],
        )
        self.assertEqual(res["decision"], "consensus")
        self.assertEqual(res["tier"], "tier_1_llm_verified")
        self.assertEqual(res["verifiedCount"], 2)

    def test_adjudicate_detects_dispute(self) -> None:
        wa = {"alignments": [{"source": "REV 12:18", "targets": ["REV 13:1a"], "kind": "partial"}]}
        wb = {"alignments": [{"source": "REV 12:18", "targets": ["REV 12:18"], "kind": "exact"}]}
        res = adjudicate.adjudicate(
            wa,
            wb,
            expected_target_verses=["REV 12:18"],
            valid_anchor_verses=["REV 12:18", "REV 13:1"],
        )
        self.assertEqual(res["decision"], "dispute")
        self.assertEqual(res["disputeCount"], 1)

    def test_adjudicate_rejects_missing_verse_coverage(self) -> None:
        wa = {"alignments": [{"source": "MAL 4:1", "targets": ["MAL 3:19"], "kind": "renumbered"}]}
        res = adjudicate.adjudicate(
            wa,
            wa,
            expected_target_verses=["MAL 4:1", "MAL 4:2"],
        )
        self.assertEqual(res["decision"], "rejected_invalid_output")
        self.assertTrue(any("MAL 4:2" in e for e in res["workerAErrors"]))

    def test_adjudicate_allows_consensual_unmapped_abstention(self) -> None:
        worker_a = {"alignments": [{"source": "JDT 1:1", "targets": [], "kind": "unmapped"}]}
        worker_b = {"alignments": [{"source": "JDT 1:1", "targets": [], "kind": "unmapped"}]}
        res = adjudicate.adjudicate(worker_a, worker_b, ["JDT 1:1"], ["JDT 1:1"])
        self.assertEqual(res["decision"], "consensus")
        self.assertEqual(res["alignments"][0]["kind"], "unmapped")
        bad = {"alignments": [{"source": "JDT 1:1", "targets": ["JDT 1:1"], "kind": "unmapped"}]}
        rejected = adjudicate.adjudicate(bad, worker_b, ["JDT 1:1"], ["JDT 1:1"])
        self.assertEqual(rejected["decision"], "rejected_invalid_output")

    def test_adjudicator_rejects_malformed_rows_even_when_both_workers_agree(self):
        valid = {"source": "AAA 1:1", "targets": ["AAA 1:1"], "kind": "exact"}
        for row in (None, {**valid, "kind": []}, {**valid, "targets": [{}]},
                    {**valid, "targets": ["AAA 1:2"]}, {**valid, "targets": ["AAA 1:1"] * 2}):
            with self.subTest(row=row):
                worker = {"alignments": [row]}
                result = adjudicate.adjudicate(worker, worker, ["AAA 1:1"], ["AAA 1:1", "AAA 1:2"])
                self.assertEqual(result["decision"], "rejected_invalid_output")
        for manifest in ([], ["AAA 1:1"] * 2):
            worker = {"alignments": [valid] if manifest else []}
            self.assertEqual(adjudicate.adjudicate(worker, worker, manifest)["decision"], "rejected_invalid_output")

    def test_application_is_idempotent_and_preserves_prior_provenance(self):
        old = {"source": "AAA 1:1", "target": "AAA 1:3", "kind": "renumber", "note": "Prior evidence"}
        profile = {"mappingOverrides": [old]}
        new = {"source": "AAA 1:2", "target": "AAA 1:4", "kind": "renumbered"}
        payload = {"status": "consensus", "mappings": [{**old, "note": "Other evidence"}, new]}
        updated, count = apply.apply_consensus_to_profile(profile, payload, base_maxima={"AAA": [4]})
        self.assertEqual(count, 1)
        self.assertEqual(updated["mappingOverrides"], [old, {**new, "kind": "renumber"}])
        self.assertEqual(apply.apply_consensus_to_profile(updated, payload, base_maxima={"AAA": [4]}),
                         (updated, 0))
        self.assertEqual(profile["mappingOverrides"], [old])

    def test_does_not_overwrite_or_shadow_prior_rules(self):
        old = {"source": "AAA 1:1-2", "target": "AAA 1:3", "kind": "merge"}
        profile = {"mappingOverrides": [old], "maxVerseOverrides": {"AAA": {"2": 0}}}
        for source, target in (("AAA 1:1-2", "AAA 1:4"), ("AAA 1:2", "AAA 1:2"),
                               ("AAA 1:3", "AAA 1:3-4"), ("AAA 1:4", "AAA 1:5"),
                               ("AAA 2:1", "AAA 1:4"), ("AAA 1:4-3:1", "AAA 1:4")):
            with self.subTest(source=source, target=target), self.assertRaises(ValueError):
                rule = {"source": source, "target": target, "kind": "renumber"}
                apply.apply_consensus_to_profile(profile, {"status": "consensus", "mappings": [rule]},
                                                 base_maxima={"AAA": [4, 3, 2]})
        self.assertEqual(profile["mappingOverrides"], [old])

    def test_cli_does_not_write_partial_or_out_of_bounds_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile, packet = Path(tmp) / "profile.json", Path(tmp) / "packet.json"
            original = json.dumps({"baseScheme": "eng", "mappingOverrides": []})
            profile.write_text(original)
            valid = {"source": "GEN 1:1", "target": "GEN 1:2", "kind": "renumbered"}
            invalid = {"source": "GEN 1:2", "target": "GEN 1:999", "kind": "renumbered"}
            command = [sys.executable, str(REPO_ROOT / "tools/swarm/apply_consensus.py"),
                       "--profile", str(profile), "--consensus", str(packet)]
            packet.write_text(json.dumps({"status": "consensus", "mappings": [valid, invalid]}))
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Outside chapter bounds", result.stderr)
            self.assertEqual(profile.read_text(), original)
            packet.write_text(json.dumps({"status": "consensus", "mappings": [valid]}))
            subprocess.run([*command, "--dry-run"], capture_output=True, check=True)
            self.assertEqual(profile.read_text(), original)
            subprocess.run(command, capture_output=True, check=True)
            self.assertEqual(json.loads(profile.read_text())["mappingOverrides"], [{**valid, "kind": "renumber"}])

    def test_apply_consensus_merges_and_rejects_text(self) -> None:
        prof = {"id": "yvp-test", "mappingOverrides": []}
        consensus = {
            "status": "consensus",
            "mappings": [
                {"source": "REV 13:1", "target": "REV 12:18-13:1", "kind": "split"},
                {"source": "JHN 3:16", "target": "JHN 3:16", "kind": "renumbered"},
            ],
        }
        updated, changed = apply.apply_consensus_to_profile(prof, consensus)
        self.assertEqual(changed, 1)
        self.assertEqual(len(updated["mappingOverrides"]), 1)

        with self.assertRaises(ValueError):
            apply.apply_consensus_to_profile(prof, {"status": "dispute", "mappings": []})
        with self.assertRaises(ValueError):
            apply.apply_consensus_to_profile(prof, {**consensus, "unmapped": [{"ref": "AAA 1:1"}]})
        with self.assertRaises(ValueError):
            apply.apply_consensus_to_profile(
                prof,
                {"status": "consensus", "mappings": [{"source": "JHN 3:16", "target": "JHN 3:16", "text": "forbidden"}]},
            )


if __name__ == "__main__":
    unittest.main()
