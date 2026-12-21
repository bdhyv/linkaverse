"""Registry-to-pilot tests use only checked-in coordinates and synthetic markers."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/swarm"))
import chapter_pilot
import prefilter
import registry_chapter
import triage
from witness_packets import expected_markers


class RegistryChapterTest(unittest.TestCase):
    def setUp(self):
        cache = ROOT / ".cache"
        cache.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=cache)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pair = self.root / "pair.json"
        self.packet = self.root / "packet.json"
        self.args = ["--profile", "yvp-83-jcb", "--chapter", "PSA.123"]

    def cli(self, *args, code=0):
        process = subprocess.run([sys.executable, str(ROOT / "tools/swarm/run_pilot.py"), "chapter", *args],
                                 capture_output=True, text=True)
        self.assertEqual(process.returncode, code, process.stderr)
        self.assertNotIn("synthetic payload", process.stdout + process.stderr)
        return json.loads(process.stdout) if not code else process.stderr

    def make_pair(self, refs, bid=83):
        pair = {"targetBibleId": bid, "anchorBibleId": 12,
                "targetVerses": [{"ref": ref, "text": "synthetic payload"} for ref in refs],
                "anchorVerses": [{"ref": "PSA 123:1", "text": "synthetic payload"}]}
        self.pair.write_text(json.dumps(pair))
        return pair

    def test_queue_signature_and_printed_bridge_survive_preparation_and_comparison(self):
        info = self.cli(*self.args, "--inspect")
        self.assertEqual(info["targetMarkers"], ["PSA 123:1", "PSA 123:2", "PSA 123:3-4"])
        p = json.loads((ROOT / "registry/profiles/yvp-83-jcb.json").read_text())
        base = json.loads((ROOT / "data/compiled/schemes/eng.json").read_text())
        queue = triage.build_queue([p], {"eng": base}, {}, {})
        row = next(r for r in triage.workload(queue, select="paired")["items"]
                   if (r["book"], r["chapter"]) == ("PSA", 123))
        self.assertEqual(row["chapterSignature"], info["chapterSignature"])
        self.assertEqual(row["targetMarkerCount"], len(info["targetMarkers"]))
        self.make_pair(info["targetMarkers"])
        args = [*self.args, "--pair", self.pair, "--expect-signature", row["chapterSignature"]]
        summary = self.cli(*args, "--prepare", self.packet)
        packet = json.loads(self.packet.read_text())
        self.assertEqual(summary["targetCount"], 3)
        self.assertEqual(packet["chapterSignature"], row["chapterSignature"])
        self.assertNotIn("mappingOverrides", packet)
        response = {"packetId": packet["packetId"], "alignments": [
            {"source": ref, "targets": [], "kind": "unmapped", "confidence": 60,
             "adjacentCheck": "verified", "boundaryCheck": "verified"} for ref in info["targetMarkers"]]}
        answers = [self.root / name for name in ("a", "b")]
        for path in answers:
            path.write_text(json.dumps(response))
        result = self.cli(*args, "--responses", *answers)
        self.assertEqual(result["decision"], "consensus")
        self.assertEqual(result["verifiedCount"], 3)
        self.assertEqual(result["chapterSignature"], row["chapterSignature"])

    def test_registry_checks_edition_signature_and_printed_units_before_writing(self):
        info = self.cli(*self.args, "--inspect")
        args = [*self.args, "--pair", self.pair, "--prepare", self.packet]
        self.make_pair(info["targetMarkers"], bid=999)
        self.assertIn("target Bible ID", self.cli(*args, code=1))
        self.make_pair(["PSA 123:1", "PSA 123:2", "PSA 123:3", "PSA 123:4"])
        self.assertIn("Target markers", self.cli(*args, code=1))
        self.assertIn("Stale chapter signature", self.cli(*args, "--expect-signature", "stale", code=1))
        self.assertFalse(self.packet.exists())

    def test_source_gap_and_dispute_do_not_start_workers(self):
        for pid, chapter, route in (("yvp-75-htb", "JOL.4", "sourceGap"),
                                    ("yvp-2692-nasb2020", "REV.13", "humanReview")):
            args = ["--profile", pid, "--chapter", chapter]
            info = self.cli(*args, "--inspect")
            self.assertEqual(info["route"], route)
            if route == "sourceGap":
                self.assertEqual(info["targetMarkers"], [])
            self.assertIn(route, self.cli(*args, "--pair", self.pair, "--workers", "a", "b", code=1))

    def test_registry_reads_omissions_and_reports_anchor_gap(self):
        info = self.cli("--profile", "yvp-111-niv11", "--chapter", "ACT.24", "--inspect")
        self.assertNotIn("ACT 24:7", info["targetMarkers"])
        self.assertIn("ACT 24:8", info["targetMarkers"])
        gap = self.cli("--profile", "yvp-823-vulg", "--chapter", "EST.12", "--inspect")
        self.assertEqual(gap["route"], "anchorGap")
        self.assertTrue(gap["targetMarkers"])

    def test_binding_changes_packet_even_when_verse_counts_do_not_change(self):
        structure, base, context = registry_chapter.load_chapter("yvp-83-jcb", "PSA", 123)
        pair = self.make_pair(expected_markers(structure, "PSA", 123))
        with patch.object(prefilter, "prefilter_structure", return_value={"flaggedChapters": []}):
            first, _ = chapter_pilot.prepare(pair, structure, base, "PSA", 123, prefilter, context=context)
            updated = {**context, "chapterSignature": "a" * 64}
            second, _ = chapter_pilot.prepare(pair, structure, base, "PSA", 123, prefilter, context=updated)
        self.assertNotEqual(first["packetId"], second["packetId"])
        self.assertEqual(first["flag"]["reasons"], ["registry_delta"])

    def test_overlapping_and_omitted_bridge_markers_are_rejected(self):
        structure = {"maxVerses": {"AAA": [4]}, "bridges": ["AAA 1:0-1", "AAA 1:3-4"]}
        self.assertEqual(expected_markers(structure, "AAA", 1), ["AAA 1:0-1", "AAA 1:2", "AAA 1:3-4"])
        for change in ({"skippedVerses": ["AAA 1:3"]}, {"skippedVerses": ["AAA 1:5"]},
                       {"bridges": ["AAA 1:1-3", "AAA 1:3-4"]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                expected_markers({**structure, **change}, "AAA", 1)
