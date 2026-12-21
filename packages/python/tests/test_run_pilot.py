from __future__ import annotations

import importlib.util
import json
import tempfile
from pathlib import Path
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_pilot():
    spec = importlib.util.spec_from_file_location(
        "run_pilot", REPO_ROOT / "tools/swarm/run_pilot.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestSwarmPilotRunner(unittest.TestCase):
    def test_forced_base_cannot_extend_an_observed_book(self):
        from linkaverse.resolver import LinkaverseEngine

        schemes = REPO_ROOT / "data/compiled/schemes"
        counts = json.loads((schemes / "eng.json").read_text())["maxVerses"]["JOL"]
        with tempfile.TemporaryDirectory() as tmp:
            profiles = Path(tmp)
            result = _load_pilot().run_pilot(
                structure={"maxVerses": {"JOL": counts}}, profile_id="sample",
                abbreviation="SMP", language="en", base_scheme_override="org",
                profiles_dir=profiles,
            )
            draft = result["profile"]
            self.assertEqual(draft["maxVerseOverrides"]["JOL"]["4"], 0)
            self.assertEqual(result["report"]["prefilter"]["totalChapters"], len(counts))
            (profiles / "sample.json").write_text(json.dumps(draft))
            engine = LinkaverseEngine.from_directories(profiles_dir=profiles)
            for source, target in (("sample", "org"), ("org", "sample"), ("sample", "sample")):
                self.assertEqual(engine.resolve("JOL 4:1", source, target).status, "unmapped")
            self.assertEqual(engine.resolve(f"JOL 3:{counts[-1]}", "sample", "sample").status, "exact")

    def test_end_to_end_usfm_to_adjudicated_profile(self) -> None:
        pilot = _load_pilot()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            usfm_dir = root / "usfm"
            usfm_dir.mkdir()
            # Synthetic 3JN with 14 verses (differs from eng's 15) + TIT with standard 3 chapters (16, 15, 15)
            (usfm_dir / "64-3JN.usfm").write_text(
                "\\id 3JN\n\\c 1\n"
                + "".join(f"\\v {v} Token {v}.\n" for v in range(1, 15)),
                encoding="utf-8",
            )
            (usfm_dir / "56-TIT.usfm").write_text(
                "\\id TIT\n"
                "\\c 1\n" + "".join(f"\\v {v} T1.{v}\n" for v in range(1, 17))
                + "\\c 2\n" + "".join(f"\\v {v} T2.{v}\n" for v in range(1, 16))
                + "\\c 3\n" + "".join(f"\\v {v} T3.{v}\n" for v in range(1, 16)),
                encoding="utf-8",
            )

            proposals_dir = root / "proposals"
            proposals_dir.mkdir()
            alignments = [
                {"source": f"3JN 1:{v}", "targets": [f"3JN 1:{v}"], "kind": "exact"}
                for v in range(1, 14)
            ] + [
                {"source": "3JN 1:14", "targets": ["3JN 1:14", "3JN 1:15"], "kind": "merged"}
            ]
            for suffix in ("worker_a", "worker_b"):
                (proposals_dir / f"3JN_1.{suffix}.json").write_text(
                    json.dumps({"alignments": alignments}), encoding="utf-8"
                )

            profile_out = root / "out/pilot-profile.json"
            report_out = root / "out/pilot-report.json"
            rc = pilot.main(
                [
                    "--source-dir", str(usfm_dir),
                    "--id", "pilot-demo",
                    "--abbreviation", "PDM",
                    "--language", "en",
                    "--base-scheme", "eng",
                    "--proposals-dir", str(proposals_dir),
                    "--profile-out", str(profile_out),
                    "--report-out", str(report_out),
                ]
            )
            self.assertEqual(rc, 0)

            profile = json.loads(profile_out.read_text(encoding="utf-8"))
            report = json.loads(report_out.read_text(encoding="utf-8"))

            self.assertEqual(profile["id"], "pilot-demo")
            self.assertEqual(profile["baseScheme"], "eng")
            self.assertEqual(profile["maxVerseOverrides"], {"3JN": {"1": 14}})
            self.assertEqual(len(profile["mappingOverrides"]), 1)
            self.assertEqual(profile["mappingOverrides"][0]["source"], "3JN 1:14")
            self.assertEqual(profile["mappingOverrides"][0]["target"], "3JN 1:14-15")

            self.assertEqual(report["prefilter"]["totalChapters"], 4)
            self.assertEqual(report["prefilter"]["mechanicalCount"], 3)
            self.assertEqual(report["prefilter"]["flaggedCount"], 1)
            self.assertEqual(report["adjudication"]["consensusChapters"], ["3JN 1"])
            self.assertEqual(report["adjudication"]["appliedOverrideCount"], 1)

    def test_disputed_chapter_emits_dispute_packet_and_rejects_text_keys(self) -> None:
        pilot = _load_pilot()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            proposals_dir = root / "proposals"
            proposals_dir.mkdir()
            wa = {
                "alignments": [
                    {"source": f"3JN 1:{v}", "targets": [f"3JN 1:{v}"], "kind": "exact"}
                    for v in range(1, 14)
                ] + [{"source": "3JN 1:14", "targets": ["3JN 1:14", "3JN 1:15"], "kind": "merged"}]
            }
            wb = {
                "alignments": [
                    {"source": f"3JN 1:{v}", "targets": [f"3JN 1:{v}"], "kind": "exact"}
                    for v in range(1, 15)
                ]
            }
            (proposals_dir / "3JN_1.worker_a.json").write_text(json.dumps(wa), encoding="utf-8")
            (proposals_dir / "3JN_1.worker_b.json").write_text(json.dumps(wb), encoding="utf-8")

            outcome = pilot.run_pilot(
                structure={"maxVerses": {"3JN": [14]}, "skippedVerses": [], "bridges": []},
                profile_id="pilot-dispute",
                abbreviation="PDS",
                language="en",
                base_scheme_override="eng",
                proposals_dir=proposals_dir,
            )
            self.assertEqual(outcome["report"]["adjudication"]["disputedChapters"], ["3JN 1"])
            self.assertEqual(outcome["profile"]["mappingOverrides"], [])
            self.assertEqual(len(outcome["disputes"]), 1)

            with self.assertRaises(ValueError):
                pilot.run_pilot(
                    structure={"maxVerses": {"3JN": [14]}, "text": "forbidden"},
                    profile_id="bad",
                    abbreviation="BAD",
                    language="en",
                )


if __name__ == "__main__":
    unittest.main()
