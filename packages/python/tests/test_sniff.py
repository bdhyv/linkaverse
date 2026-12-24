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
            ["--id", "sample-nt", "--abbr", "SMP", "--lang", "en", "--base-scheme", "eng"],
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        draft = json.loads(res.stdout)
        self.assertEqual(draft["id"], "sample-nt")
        base = json.loads((ROOT / f"data/compiled/schemes/{draft['baseScheme']}.json").read_text())
        for chapter in range(4, len(base["maxVerses"]["JHN"]) + 1):
            self.assertEqual(draft["maxVerseOverrides"]["JHN"][str(chapter)], 0)
        self.assertEqual(draft["omissions"], [])
        self.assertEqual([item["ref"] for item in draft["unmapped"]], ["JHN 1", "JHN 2"])
        self.assertEqual(draft["bridges"], ["JHN 1:1-2"])
        self.assertTrue(draft["fingerprint"].startswith("sha256:"))

        bad = self._run_sniff({"maxVerses": {"JHN": [51]}, "text": "forbidden"})
        self.assertNotEqual(bad.returncode, 0)
        self.assertEqual(bad.stdout, "")

    def test_equal_scores_are_not_high_confidence_or_an_implicit_base(self):
        payload = {"maxVerses": {"AAA": [3]}}
        report = json.loads(self._run_sniff(payload, ["--report"]).stdout)
        self.assertTrue(report["requiresBaseChoice"])
        self.assertEqual(report["confidence"], "low")
        self.assertGreater(len(report["bestSchemes"]), 1)
        rejected = self._run_sniff(payload)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn("--base-scheme", rejected.stderr)
        self.assertEqual(rejected.stdout, "")
        draft = json.loads(self._run_sniff(payload, ["--base-scheme", "org"]).stdout)
        self.assertEqual(draft["baseScheme"], "org")
        self.assertEqual(draft["unmapped"][0]["side"], "source")

    def test_invalid_structure_never_reaches_the_report_or_draft(self):
        for change in (
            {"maxVerses": {"AAA": [True]}}, {"maxVerses": {"AAA": ["4"]}},
            {"maxVerses": {"AAA": [10000]}}, {"maxVerses": {"AAA": None}},
            {"bridges": "AAA 1:2-3"}, {"bridges": ["AAA 1:1-5"]},
            {"bridges": ["AAA 1:1-2", "AAA 1:2-4"]},
            {"bridges": ["AAA 1:1-3"], "skippedVerses": ["AAA 1:2"]},
            {"skippedVerses": ["AAA 1:2", "AAA 1:2"]}, {"skippedVerses": ["AAA 1:4"]},
            {"skippedVerses": ["BBB 1:1"]}, {"skippedVerses": ["not-a-coordinate"]},
            {"unrecognized": "metadata"},
        ):
            with self.subTest(change=change):
                res = self._run_sniff({"maxVerses": {"AAA": [4]}, **change}, ["--report"])
                self.assertNotEqual(res.returncode, 0)
                self.assertNotIn("Traceback", res.stderr)
                self.assertEqual(res.stdout, "")

    def test_subverse_bridges_survive_report_but_never_round_into_a_draft(self):
        structure = {"maxVerses": {"AAA": [3]}, "bridges": ["AAA 1:1b-2a", "AAA 1:2b-3"]}
        report = self._run_sniff(structure, ["--report"])
        self.assertEqual(json.loads(report.stdout)["bridges"], structure["bridges"])
        draft = self._run_sniff(structure, ["--base-scheme", "eng"])
        self.assertNotEqual(draft.returncode, 0)
        self.assertIn("Subverse bridges", draft.stderr)
        self.assertEqual(draft.stdout, "")

    def test_duplicate_keys_and_invalid_profile_ids_rejected(self):
        res = subprocess.run([sys.executable, str(SNIFF), "--report"],
                             input='{"maxVerses":{"AAA":[2],"AAA":[4]}}', capture_output=True, text=True)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("duplicate JSON key", res.stderr)
        bad = self._run_sniff({"maxVerses": {"AAA": [3]}}, ["--base-scheme", "eng", "--id", "bad/id"])
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn("$.id", bad.stderr)
        self.assertEqual(bad.stdout, "")


if __name__ == "__main__":
    unittest.main()
