"""Offline worker contract tests using only synthetic coordinates."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/swarm"))
import adjudicate


def row(source, kind, *targets):
    return {"source": source, "kind": kind, "targets": list(targets)}


class AdjudicateTest(unittest.TestCase):
    anchors = ["AAA 1:1", "AAA 1:2", "AAA 1:3", "AAA 2:1", "AAA 4:1", "BBB 1:1"]

    def decide(self, rows, anchors=None):
        # Order of worker rows need not agree; the manifest orders the result.
        return adjudicate.adjudicate(
            {"alignments": rows}, {"alignments": rows[::-1]},
            [r["source"] for r in rows], self.anchors if anchors is None else anchors,
        )

    def test_manifests_reject_reversed_or_overlapping_printed_units(self):
        for refs in (["AAA 1:2-1"], ["AAA 1:1-1"], ["AAA 1:1-3", "AAA 1:2a"],
                     ["AAA 1:1", "AAA 1:1a"], ["AAA 1:0-1", "AAA 1:1-3"]):
            with self.subTest(refs=refs):
                result = self.decide([row(ref, "unmapped") for ref in refs])
                self.assertIn("manifestErrors", result)
                for anchors in (refs, set(refs)):
                    self.assertIn("manifestErrors", self.decide([row("AAA 1:1", "unmapped")], anchors))
        for anchors in ({"AAA 1:1", None}, ["AAA 1:1", "AAA 1:1"]):
            self.assertIn("manifestErrors", self.decide([row("AAA 1:1", "exact", "AAA 1:1")], anchors))

    def test_unsupported_relation_shapes_and_lossy_ranges_never_reach_consensus(self):
        for kind, targets in (
            ("renumbered", ["AAA 1:1"]), ("renumbered", ["AAA 1:2", "AAA 1:3"]),
            ("renumbered", ["AAA 1:2a"]), ("split", ["AAA 1:2"]),
            ("split", ["AAA 1:1", "AAA 1:3"]), ("split", ["AAA 1:3", "AAA 1:2"]),
            ("split", ["AAA 1:1", "BBB 1:1"]), ("split", ["AAA 1:2", "AAA 2:1"]),
            ("split", ["AAA 2:1", "AAA 4:1"]), ("partial", ["AAA 1:1a", "AAA 1:1"]),
            ("partial", ["AAA 1:1"]), ("partial", ["AAA 1:2"]),
            ("partial", ["AAA 1:1", "AAA 1:2a", "AAA 1:3"]), ("partial", ["AAA 1:4a"]),
            ("merged", ["AAA 1:1", "AAA 1:3"]), ("merged", ["AAA 1:1"]),
        ):
            with self.subTest(kind=kind, targets=targets):
                result = self.decide([row("AAA 1:1", kind, *targets)])
                self.assertEqual(result["decision"], "rejected_invalid_output")

    def test_competing_whole_and_part_claims_and_interrupted_merges(self):
        for rows in (
            [row("AAA 1:1", "exact", "AAA 1:1"), row("AAA 1:2", "partial", "AAA 1:1a")],
            [row("AAA 1:1", "partial", "AAA 1:1a"), row("AAA 1:2", "partial", "AAA 1:1a")],
            [row("AAA 1:1", "split", "AAA 1:1", "AAA 1:2"), row("AAA 1:2", "exact", "AAA 1:2")],
            [row("AAA 1:1", "merged", "AAA 1:3"), row("AAA 1:2", "unmapped"),
             row("AAA 1:3", "merged", "AAA 1:3")],
            [row("AAA 1:1", "merged", "AAA 1:3"), row("AAA 1:2", "merged", "AAA 1:3"),
             row("AAA 1:3", "exact", "AAA 1:3")],
        ):
            with self.subTest(rows=rows):
                self.assertEqual(self.decide(rows)["decision"], "rejected_invalid_output")

    def test_both_merge_conventions_bridges_and_disjoint_parts(self):
        for rows in (
            [row("AAA 1:1", "merged", "AAA 1:1"), row("AAA 1:2", "merged", "AAA 1:1")],
            [row("AAA 1:1", "merged", "AAA 1:1", "AAA 1:2")],
            [row("AAA 1:0-1", "split", "AAA 1:3", "AAA 2:1")],
            [row("AAA 1:1", "partial", "AAA 1:1a"), row("AAA 1:2", "partial", "AAA 1:1b")],
        ):
            with self.subTest(rows=rows):
                result = self.decide(rows)
                self.assertEqual(result["decision"], "consensus", result)
                self.assertEqual(result["alignments"], rows)

    def test_agreed_abstention_counts_as_coverage_not_mapping(self):
        rows = [row("AAA 1:1", "exact", "AAA 1:1"), row("AAA 1:2", "unmapped")]
        result = self.decide(rows)
        self.assertEqual(result["verifiedCount"], 2)
        self.assertEqual(result["mappedCount"], 1)
        self.assertEqual(result["abstentionCount"], 1)
        self.assertEqual(result["alignments"], rows)
        self.assertEqual(self.decide([rows[0], row("AAA 1:2", "unmapped", "AAA 1:2")])["decision"],
                         "rejected_invalid_output")

    def test_worker_json_cannot_silently_overwrite_an_uncertain_check(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            adjudicate.load_response(
                '{"alignments":[{"boundaryCheck":"ambiguous","boundaryCheck":"verified"}]}'
            )

    def test_standalone_cli_rejects_reused_worker_file_and_missing_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, manifest, out = [Path(tmp) / name for name in ("a", "b", "manifest", "out")]
            for path in (a, b):
                path.write_text(json.dumps({"alignments": [row("AAA 1:1", "unmapped")]}))
            for second, data in ((a, {"targetVerses": ["AAA 1:1"]}), (b, {})):
                manifest.write_text(json.dumps(data))
                code = adjudicate.main(["--worker-a", str(a), "--worker-b", str(second),
                                        "--manifest", str(manifest), "--out", str(out)])
                self.assertEqual(code, 2)
                self.assertEqual(json.loads(out.read_text())["decision"], "rejected_invalid_output")
