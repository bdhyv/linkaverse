"""Offline rubric checks, including direct adjudication of worker proposals."""

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools/swarm"))
import adjudicate
import chapter_pilot
import prefilter


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        self.refs = ["AAA 1:1", "AAA 1:2"]
        markers = [{"ref": ref} for ref in self.refs]
        self.packet = {"packetId": "synthetic", "rubric": chapter_pilot.RUBRIC,
                       "targetVerses": markers, "anchorVerses": markers}
        self.a = {"packetId": "synthetic", "alignments": [
            {"source": ref, "kind": "exact", "targets": [ref], "confidence": 90,
             "adjacentCheck": "verified", "boundaryCheck": "verified", "note": "private payload"}
            for ref in self.refs]}
        self.b = deepcopy(self.a)
        self.b["alignments"].reverse()

    def direct(self):
        return adjudicate.adjudicate(self.a, self.b, self.refs, self.refs)

    def compare(self):
        return chapter_pilot.compare(self.packet, [self.a, self.b], adjudicate)

    def test_rubric_checks_cannot_be_bypassed_by_direct_adjudication(self):
        self.b["alignments"][0].update(boundaryCheck="insufficient_context")
        self.b["alignments"][1].update(kind="unmapped", targets=[], adjacentCheck="ambiguous")
        for result in (self.direct(), self.compare()):
            self.assertEqual(result["decision"], "dispute")
            self.assertIsNone(result["tier"])
            self.assertEqual(result["disputeCount"], 2)
            self.assertEqual([r["source"] for r in result["disputes"]], self.refs)
            self.assertEqual(result["reviewChecks"][1]["workerB"]["boundaryCheck"], "insufficient_context")
            self.assertNotIn("private payload", json.dumps(result))

    def test_confidence_is_independent_of_agreement(self):
        self.b["alignments"][1]["confidence"] = 0
        result = self.compare()
        self.assertEqual(result["decision"], "consensus")
        self.assertEqual(result["rubricVersion"], 2)
        self.assertEqual(result["reviewChecks"][0]["workerB"]["confidence"], 0)
        self.assertNotIn("private payload", json.dumps(result))

    def test_malformed_or_incomplete_evidence_is_not_verified(self):
        for field, value in (("adjacentCheck", []), ("boundaryCheck", {}), ("confidence", True),
                             ("confidence", -1), ("confidence", 101), ("confidence", 90.5)):
            with self.subTest(field=field, value=value):
                self.b = deepcopy(self.a)
                self.b["alignments"][0][field] = value
                self.assertEqual(self.direct()["decision"], "rejected_invalid_output")
                with self.assertRaises(ValueError):
                    self.compare()
        self.b["alignments"][0] = {"source": "AAA 1:1", "kind": "exact", "targets": ["AAA 1:1"]}
        self.assertEqual(self.direct()["decision"], "rejected_invalid_output")

    def test_two_workers_must_answer_the_same_packet(self):
        self.b["packetId"] = "stale"
        self.assertEqual(self.direct()["decision"], "rejected_invalid_output")
        with self.assertRaises(ValueError):
            self.compare()
        with self.assertRaises(ValueError):
            chapter_pilot.compare(self.packet, [self.a], adjudicate)
        with self.assertRaisesRegex(ValueError, "distinct anchor"):
            chapter_pilot.prepare({"targetBibleId": 9, "anchorBibleId": 9}, {}, {}, "AAA", 1, prefilter)

    def test_mixed_part_and_whole_boundary_dispute_is_not_invalid(self):
        self.packet["targetVerses"] = [{"ref": "AAA 2:1"}]
        self.packet["anchorVerses"] = [{"ref": "AAA 1:2"}, {"ref": "AAA 2:1"}]
        for worker, kind in ((self.a, "partial"), (self.b, "split")):
            worker["alignments"] = [{**worker["alignments"][0], "source": "AAA 2:1", "kind": kind,
                                     "targets": ["AAA 1:2b", "AAA 2:1"]}]
        self.assertEqual(self.compare()["decision"], "dispute")
