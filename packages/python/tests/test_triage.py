"""Chapter triage must preserve edition-specific evidence and complete-review scope."""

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
