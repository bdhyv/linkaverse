"""Exercise the pilot CLI with a local artificial corpus and two worker adapters."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RUNNER = ROOT / "tools/swarm/run_pilot.py"


class PilotTest(unittest.TestCase):
    def setUp(self):
        cache = ROOT / ".cache"
        cache.mkdir(exist_ok=True)
        work = tempfile.TemporaryDirectory(dir=cache)
        self.addCleanup(work.cleanup)
        self.work = Path(work.name)
        self.pair = {
            "targetVerses": [{"ref": "GEN 1:1-2", "text": "private marker"}],
            "anchorVerses": [{"ref": f"GEN 1:{n}", "text": f"marker {n}"} for n in (1, 2)],
        }
        self.put("pair", self.pair)
        self.put("structure", {"maxVerses": {"GEN": [2]}, "bridges": ["GEN 1:1-2"]})
        self.put("base", {"id": "fixture", "maxVerses": {"GEN": [2]}})

    def put(self, name, value):
        (self.work / name).write_text(json.dumps(value))

    def run_cli(self, *mode):
        return subprocess.run(
            [sys.executable, str(RUNNER), "chapter", "--pair", str(self.work / "pair"),
             "--structure", str(self.work / "structure"), "--base", str(self.work / "base"),
             "--chapter", "GEN.1", *mode], text=True, capture_output=True,
        )

    def test_independent_adapters_receive_same_packet_and_return_only_coordinates(self):
        script = (
            "#!/usr/bin/env python3\nimport json, sys\np = json.load(sys.stdin)\n"
            "row = dict(source=p['targetVerses'][0]['ref'], kind='split', "
            "targets=[v['ref'] for v in p['anchorVerses']])\n"
            "print(json.dumps(dict(packetId=p['packetId'], alignments=[row])))\n"
        )
        programs = []
        for name in ("worker-a", "worker-b"):
            prog = self.work / name
            prog.write_text(script)
            prog.chmod(0o700)
            programs.append(prog)
        run = self.run_cli("--workers", *programs)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["verifiedCount"], 1)
        self.assertNotIn("private marker", run.stdout)

    def test_dispute_and_stale_reply(self):
        out = self.work / "packet"
        run = self.run_cli("--prepare", out)
        self.assertEqual(run.returncode, 0, run.stderr)
        packet = json.loads(out.read_text())
        for name, number in (("a", 1), ("b", 2)):
            self.put(name, {"packetId": packet["packetId"], "alignments": [
                {"source": "GEN 1:1-2", "targets": [f"GEN 1:{number}"], "kind": "partial"}]})
        run = self.run_cli("--responses", self.work / "a", self.work / "b")
        self.assertEqual(run.returncode, 2)
        self.assertEqual(json.loads(run.stdout)["decision"], "dispute")
        self.pair["anchorVerses"][0]["text"] = "different witness"
        self.put("pair", self.pair)
        run = self.run_cli("--responses", self.work / "a", self.work / "b")
        self.assertEqual(run.returncode, 1)
        self.assertIn("different packet", run.stderr)

    def test_truncated_target_and_outside_cache(self):
        out = self.work / "packet"
        self.put("structure", {"maxVerses": {"GEN": [3]}, "bridges": ["GEN 1:1-2"]})
        run = self.run_cli("--prepare", out)
        self.assertEqual(run.returncode, 1)
        self.assertFalse(out.exists())
        self.put("structure", {"maxVerses": {"GEN": [2]}, "bridges": ["GEN 1:1-2"]})
        with tempfile.TemporaryDirectory() as outside:
            run = self.run_cli("--prepare", Path(outside) / "private")
            self.assertEqual(run.returncode, 1)
            self.assertFalse((Path(outside) / "private").exists())

    def test_duplicate_targets_cannot_yield_consensus(self):
        out = self.work / "packet"
        self.assertEqual(self.run_cli("--prepare", out).returncode, 0)
        packet = json.loads(out.read_text())
        invalid = {"packetId": packet["packetId"], "alignments": [
            {"source": "GEN 1:1-2", "targets": ["GEN 1:1", "GEN 1:1"], "kind": "split"}]}
        for path in ("a", "b"):
            self.put(path, invalid)
        run = self.run_cli("--responses", self.work / "a", self.work / "b")
        self.assertEqual(run.returncode, 1)
        self.assertIn("Repeated anchor", run.stderr)

    def test_unflagged_chapter_skips_workers(self):
        self.pair["targetVerses"] = self.pair["anchorVerses"]
        self.put("pair", self.pair)
        self.put("structure", {"maxVerses": {"GEN": [2]}})
        run = self.run_cli("--workers", "unused-a", "unused-b")
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["decision"], "not_flagged")
