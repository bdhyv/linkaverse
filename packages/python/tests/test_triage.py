"""Chapter triage must preserve edition-specific evidence and complete-review scope."""

import argparse
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/swarm"))
import triage


class TriageTest(unittest.TestCase):
    def setUp(self):
        self.schemes = {"eng": {"id": "eng", "maxVerses": {"GEN": [5, 5]}}}

    def profile(self, pid, bridges=(), **extra):
        return {"id": pid, "fingerprint": "fixture", "baseScheme": "eng",
                "bridges": list(bridges), **extra}

    def test_cluster_weight_with_separate_edition_evidence(self):
        a = self.profile("yvp-1", ["GEN 1:3-5"], maxVerseOverrides={"GEN": {"1": 4}})
        b = self.profile("yvp-2", ["GEN 1:3-5"], maxVerseOverrides={"GEN": {"1": 4}})
        c = self.profile("yvp-3", ["GEN 1:1-2"])
        d = self.profile("yvp-4")
        report = triage.build_queue([d, c, b, a], self.schemes, {}, {})
        rows = report["dualAgentVerification"]
        self.assertEqual([r["profiles"] for r in rows], [["yvp-1", "yvp-2"], ["yvp-3"]])
        self.assertEqual([r["score"] for r in rows], [12, 8])
        self.assertEqual(rows[0]["impact"], 3)  # The terminal verse also differs in the count table.
        self.assertEqual(rows[0]["clusterSize"], 4)
        self.assertEqual(report, triage.build_queue([b, a, c, d], self.schemes, {}, {}))

    def test_same_fingerprint_does_not_transfer_review(self):
        a = self.profile("yvp-1", ["GEN 1:1-2"])
        b = self.profile("yvp-2", ["GEN 1:1-2"])
        report = triage.build_queue([a, b], self.schemes, {}, {})
        sig = report["dualAgentVerification"][0]["chapterSignature"]
        reviews = {("yvp-1", "GEN", 1): sig}
        report = triage.build_queue([a, b], self.schemes, reviews, {})
        self.assertEqual(report["verifiedProfileChaptersExcluded"], 1)
        self.assertEqual(report["dualAgentVerification"][0]["profiles"], ["yvp-2"])
        a["bridges"] = ["GEN 1:2-3"]
        report = triage.build_queue([a], self.schemes, reviews, {})
        self.assertEqual(report["verifiedProfileChaptersExcluded"], 0)
        self.assertEqual(report["queueSizes"]["dualAgentVerification"], 1)

    def test_dispute_overrides_review_and_can_create_a_candidate(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "yvp-1"
            folder.mkdir()
            record = {"decision": "dispute", "disputes": [
                {"source": "GEN 1:2"}, {"source": "GEN 1:4-5"}, {"source": "GEN 2:1"}]}
            (folder / "GEN-1.json").write_text(json.dumps(record))
            disputes = triage.load_disputes(Path(tmp))
        a = self.profile("yvp-1", ["GEN 1:1-2"])
        sig = triage.build_queue([a], self.schemes, {}, {})["dualAgentVerification"][0]["chapterSignature"]
        report = triage.build_queue([a], self.schemes, {("yvp-1", "GEN", 1): sig}, disputes)
        self.assertEqual(report["dualAgentVerification"], [])
        self.assertEqual([r["impact"] for r in report["humanReview"]], [4, 1])
        self.assertEqual(report["humanReview"][0]["disputedSources"], ["GEN 1:2", "GEN 1:4-5"])

    def test_cross_chapter_map_and_omission_count_unique_verses(self):
        p = self.profile("yvp-1", omissions=[{"ref": "GEN 2:1", "reason": "editorial"}],
                         mappingOverrides=[{"source": "GEN 1:5-2:2", "target": "GEN 1:1-3",
                                            "kind": "parallel_range"}])
        rows = triage.build_queue([p], self.schemes, {}, {})["dualAgentVerification"]
        self.assertEqual([(r["chapter"], r["impact"]) for r in rows], [(2, 2), (1, 1)])

    def test_workload_counts_edition_chapters_before_limiting(self):
        profiles = [self.profile(f"yvp-{i}", ["GEN 1:1-2"],
                                 maxVerseOverrides={"GEN": {"2": 0, "3": 7}}) for i in range(3)]
        disputes = {("yvp-1", "GEN", 2): {"GEN 2:1"}}
        queue = triage.build_queue(profiles, self.schemes, {}, disputes)
        report = triage.workload(queue, select="paired", limit=1)
        self.assertEqual(report["pendingProfiles"], 3)
        self.assertEqual(report["pendingProfileChapters"], 9)
        self.assertEqual({k: v["profileChapters"] for k, v in report["byRoute"].items()},
                         {"paired": 3, "sourceGap": 2, "anchorGap": 3, "humanReview": 1})
        self.assertEqual([r["profile"] for r in report["items"]], ["yvp-0"])
        held = triage.workload(queue, select="humanReview", profile="yvp-1")
        self.assertEqual(held["pendingProfileChapters"], 3)
        self.assertEqual(held["items"][0]["disputedSources"], ["GEN 2:1"])

    def test_planning_counts_printed_markers_per_edition_before_limiting(self):
        profiles = [self.profile(f"yvp-{i}", ["GEN 1:1-3"],
                                 omissions=[{"ref": "GEN 1:4", "reason": "editorial"}],
                                 maxVerseOverrides={"GEN": {"2": 0, "3": 2}}) for i in range(3)]
        queue = triage.build_queue(profiles, self.schemes, {}, {})
        report = triage.workload(queue, select="paired", limit=1)
        self.assertEqual(report["byRoute"]["paired"]["targetMarkerCount"], 6)
        self.assertEqual(report["byRoute"]["sourceGap"]["targetMarkerCount"], 0)
        self.assertEqual(report["byRoute"]["anchorGap"]["targetMarkerCount"], 6)
        self.assertEqual(report["items"][0]["targetMarkerCount"], 2)
        self.assertEqual(report["selectedMarkerCount"], 2)
        self.assertEqual(triage.workload(queue, select="paired", profile="yvp-1")["selectedMarkerCount"], 2)

    def test_shards_are_disjoint_complete_and_stable_across_reviews(self):
        profiles = [self.profile(f"yvp-{i}", ["GEN 1:1-2", "GEN 2:2-3"]) for i in range(20)]
        queue = triage.build_queue(profiles, self.schemes, {}, {})
        seen = set()
        for index in range(1, 5):
            report = triage.workload(queue, select="paired", shard=(index, 4))
            ids = {r["profile"] for r in report["items"]}
            self.assertTrue(ids.isdisjoint(seen))
            seen.update(ids)
            self.assertEqual(len(report["items"]), len(ids) * 2)
            reviewed = {(p["id"], "GEN", 1): next(r["chapterSignature"] for r in
                        queue["dualAgentVerification"] if r["chapter"] == 1) for p in profiles}
            new_queue = triage.build_queue(list(reversed(profiles)), self.schemes, reviewed, {})
            remaining = triage.workload(new_queue, select="paired", shard=(index, 4))
            self.assertEqual({r["profile"] for r in remaining["items"]}, ids)
        self.assertEqual(seen, {p["id"] for p in profiles})

    def test_shard_numbers_are_one_based(self):
        self.assertEqual(triage.shard_spec("2/3"), (2, 3))
        for value in ("0/2", "2/1", "1/0", "2", "-1/4"):
            with self.assertRaises(argparse.ArgumentTypeError):
                triage.shard_spec(value)

    def test_ledger_requires_unique_coordinates_and_local_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "docs/audits/fixture.md"
            path.parent.mkdir(parents=True)
            path.write_text("Structural review")
            row = {"profile": "yvp-1", "book": "GEN", "chapter": 1, "chapterSignature": "a" * 64,
                   "evidence": "docs/audits/fixture.md"}
            self.assertEqual(triage.review_index([row], root), {("yvp-1", "GEN", 1): "a" * 64})
            for bad in ({"chapter": True}, {"chapter": 0}, {"chapterSignature": "abc"},
                        {"evidence": "docs/audits/missing.md"}, {"evidence": "docs/audits/../audits/fixture.md"},
                        {"text": "unexpected"}):
                with self.assertRaises(ValueError):
                    triage.review_index([{**row, **bad}], root)
            with self.assertRaisesRegex(ValueError, "Duplicate review"):
                triage.review_index([row, {**row, "chapterSignature": "b" * 64}], root)
