"""Unit tests for tools/sniff.py structural versification sniffer."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SNIFF = ROOT / "tools/sniff.py"


class TestStructuralSniffer(unittest.TestCase):
    def _run_sniff(self, payload: dict, extra_args: list[str] | None = None) -> subprocess.CompletedProcess:
        cmd = [sys.executable, str(SNIFF)] + (extra_args or [])
        return subprocess.run(
            cmd,
            input=json.dumps(payload),
            capture_output=True,
            text=True,
        )

    def test_identifies_eng_and_matches_existing_cluster(self) -> None:
        eng = json.loads((ROOT / "data/compiled/schemes/eng.json").read_text(encoding="utf-8"))
        mv = {b: list(ch) for b, ch in eng["maxVerses"].items() if b in {
            "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT", "1SA", "2SA",
            "1KI", "2KI", "1CH", "2CH", "EZR", "NEH", "EST", "JOB", "PSA", "PRO",
            "ECC", "SNG", "ISA", "JER", "LAM", "EZK", "DAN", "HOS", "JOL", "AMO",
            "OBA", "JON", "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL",
            "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
            "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
            "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
        }}
        mv["REV"][11] = 17  # REV 12=17 (cluster-001 signature)
        res = self._run_sniff({"maxVerses": mv}, ["--report"])
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertEqual(report["baseScheme"], "eng")
        self.assertEqual(report["confidence"], "high")
        self.assertIn("yvp-111-niv11", report["matchingProfiles"])
        self.assertEqual(report["maxVerseOverrides"], {"REV": {"12": 17}})

    def test_detects_french_hybrid_pattern(self) -> None:
        org = json.loads((ROOT / "data/compiled/schemes/org.json").read_text(encoding="utf-8"))
        eng = json.loads((ROOT / "data/compiled/schemes/eng.json").read_text(encoding="utf-8"))
        # Build a hybrid: org Psalms + eng everything else
        mv = {b: list(eng["maxVerses"][b]) for b in eng["maxVerses"] if b in org["maxVerses"]}
        mv["PSA"] = list(org["maxVerses"]["PSA"])
        res = self._run_sniff({"maxVerses": mv}, ["--report"])
        self.assertEqual(res.returncode, 0, res.stderr)
        report = json.loads(res.stdout)
        self.assertIn("org_psalms_with_eng_ot_boundaries", report["hybridHints"])

    def test_emits_draft_profile_and_rejects_text_keys(self) -> None:
        res = self._run_sniff(
            {"maxVerses": {"JHN": [51, 25, 36]}, "skippedVerses": ["JHN 2:4"], "bridges": ["JHN 1:1-2"]},
            ["--id", "sample-nt", "--abbr", "SMP", "--lang", "en"],
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        draft = json.loads(res.stdout)
        self.assertEqual(draft["id"], "sample-nt")
        base = json.loads((ROOT / f"data/compiled/schemes/{draft['baseScheme']}.json").read_text())
        for chapter in range(4, len(base["maxVerses"]["JHN"]) + 1):
            self.assertEqual(draft["maxVerseOverrides"]["JHN"][str(chapter)], 0)
        self.assertEqual(draft["omissions"][0]["ref"], "JHN 2:4")
        self.assertEqual(draft["bridges"], ["JHN 1:1-2"])
        self.assertTrue(draft["fingerprint"].startswith("sha256:"))

        bad = self._run_sniff({"maxVerses": {"JHN": [51]}, "text": "forbidden"})
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(bad.stdout, "")


if __name__ == "__main__":
    unittest.main()
