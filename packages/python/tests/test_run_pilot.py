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

    def _propose(self, chapters):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        schemes = root / "schemes"
        schemes.mkdir()
        base = {"id": "anchor", "name": "Anchor", "maxVerses": {"AAA": [4, 3, 0, 2], "BBB": [2]}}
        (schemes / "anchor.json").write_text(json.dumps(base))
        self.schemes = schemes
        self.profiles = root / "profiles"
        self.profiles.mkdir()
        for ch, chapter in enumerate(chapters, 1):
            rows = [{"source": f"AAA {ch}:{v}", "targets": targets, "kind": kind}
                    for v, (kind, targets) in enumerate(chapter, 1)]
            for worker in ("a", "b"):
                (root / f"AAA_{ch}.worker_{worker}.json").write_text(json.dumps({"alignments": rows}))
        return _load_pilot().run_pilot(
            structure={"maxVerses": {"AAA": list(map(len, chapters))}},
            profile_id="example", abbreviation="EX", language="en",
            schemes_dir=schemes, profiles_dir=self.profiles, proposals_dir=root)

    def _resolve(self, profile, ref, source="example", target="anchor"):
        from linkaverse.resolver import LinkaverseEngine
        (self.profiles / "example.json").write_text(json.dumps(profile))
        engine = LinkaverseEngine.from_directories(self.schemes, self.profiles)
        return engine.resolve(ref, source, target)

    def test_unrepresentable_chapter_is_held_without_partial_writes(self):
        for kind, targets in (
            ("split", ["AAA 1:1", "AAA 1:3"]), ("split", ["AAA 1:2", "AAA 1:1"]),
            ("split", ["AAA 1:1", "BBB 1:2"]), ("split", ["AAA 1:1", "AAA 1:1"]),
            ("split", ["AAA 1:1a", "AAA 1:1b"]), ("split", ["AAA 2:3", "AAA 4:1"]),
            ("split", ["AAA 1:3", "AAA 2:1"]), ("split", ["AAA 1:2"]),
            ("renumbered", ["AAA 3:0"]), ("renumbered", ["AAA 1:5"]),
            ("renumbered", ["AAA 2:2"]), ("exact", ["BBB 1:1"]),
            ("absent_textual_variant", []), ("absent_canon", []),
        ):
            with self.subTest(kind=kind, targets=targets):
                result = self._propose([[("renumbered", ["AAA 2:2"]), (kind, targets)]])
                report = result["report"]["adjudication"]
                self.assertEqual(report["rejectedChapters"], ["AAA 1"])
                self.assertEqual(report["consensusChapters"], [])
                self.assertEqual(result["profile"]["mappingOverrides"], [])
                self.assertEqual(result["profile"]["unmapped"][0]["ref"], "AAA 1")
                self.assertEqual(self._resolve(result["profile"], "AAA 1:1").status, "unmapped")

    def test_lossless_chapter_boundary_and_abstention(self):
        result = self._propose([[("split", ["AAA 1:4", "AAA 2:1"]), ("unmapped", [])]])
        profile = result["profile"]
        self.assertEqual(profile["mappingOverrides"][0]["target"], "AAA 1:4-2:1")
        self.assertEqual(profile["unmapped"][0]["ref"], "AAA 1:2")
        self.assertEqual(profile["unmapped"][0]["side"], "source")
        self.assertEqual(result["report"]["adjudication"]["consensusAbstentionCount"], 1)
        self.assertEqual(self._resolve(profile, "AAA 1:2").status, "unmapped")
        inverse = self._resolve(profile, "AAA 2:1", "anchor", "example")
        self.assertEqual(inverse.targets[0].format(), "AAA 1:1")

    def test_no_workers_or_one_worker_cannot_silently_certify_an_identity(self):
        self._propose([[("exact", ["AAA 1:1"])]])
        root = self.profiles.parent
        (root / "AAA_1.worker_b.json").unlink()
        for directory in (None, root):
            result = _load_pilot().run_pilot(
                structure={"maxVerses": {"AAA": [1, 3]}}, profile_id="example",
                abbreviation="EX", language="en", schemes_dir=self.schemes,
                profiles_dir=self.profiles, proposals_dir=directory)
            self.assertEqual(result["report"]["adjudication"]["pendingChapters"], ["AAA 1"])
            for source, target in (("example", "anchor"), ("anchor", "example")):
                self.assertEqual(self._resolve(result["profile"], "AAA 1:1", source, target).status, "unmapped")
                self.assertEqual(self._resolve(result["profile"], "AAA 2:1", source, target).status, "exact")

    def test_consensus_releases_reviewed_chapter_but_not_the_skipped_marker(self):
        self._propose([[("exact", ["AAA 1:1"])]])
        root = self.profiles.parent
        rows = [{"source": f"AAA 1:{v}", "targets": [f"AAA 1:{v}"], "kind": "exact"} for v in (1, 3, 4)]
        for worker in ("a", "b"):
            (root / f"AAA_1.worker_{worker}.json").write_text(json.dumps({"alignments": rows}))
        result = _load_pilot().run_pilot(
            structure={"maxVerses": {"AAA": [4]}, "skippedVerses": ["AAA 1:2"]},
            profile_id="example", abbreviation="EX", language="en", schemes_dir=self.schemes,
            profiles_dir=self.profiles, proposals_dir=root)
        self.assertEqual(result["report"]["adjudication"]["consensusChapters"], ["AAA 1"])
        self.assertEqual(result["report"]["skippedVerses"], ["AAA 1:2"])
        self.assertEqual(result["profile"]["omissions"], [])
        for source, target in (("example", "anchor"), ("anchor", "example")):
            for verse in (1, 3, 4):
                self.assertEqual(self._resolve(result["profile"], f"AAA 1:{verse}", source, target).status, "exact")
            missing = self._resolve(result["profile"], "AAA 1:2", source, target)
            self.assertEqual((missing.status, missing.targets, missing.fallback), ("unmapped", (), None))

    def test_many_to_one_merge_preserves_both_source_points(self):
        result = self._propose([[("merged", ["AAA 1:3"]), ("merged", ["AAA 1:3"])]])
        rule, = result["profile"]["mappingOverrides"]
        self.assertEqual((rule["source"], rule["target"], rule["kind"]), ("AAA 1:1-2", "AAA 1:3", "merge"))
        inverse = self._resolve(result["profile"], "AAA 1:3", "anchor", "example")
        self.assertEqual(inverse.targets[0].format(), "AAA 1:1-2")

    def test_an_exact_anchor_cannot_be_reassigned_by_another_chapter(self):
        result = self._propose([[("exact", ["AAA 1:1"])], [("renumbered", ["AAA 1:1"])]])
        self.assertEqual(result["report"]["adjudication"]["rejectedChapters"], ["AAA 2"])
        self.assertEqual(result["profile"]["mappingOverrides"], [])

    def test_dropped_identity_still_conflicts_with_a_later_part(self):
        result = self._propose([[("exact", ["AAA 1:1"])], [("partial", ["AAA 1:1b"])]])
        self.assertEqual(result["report"]["adjudication"]["rejectedChapters"], ["AAA 2"])
        self.assertEqual(result["profile"]["mappingOverrides"], [])
        parts = self._propose([[("partial", ["AAA 1:1a"])], [("partial", ["AAA 1:1b"])]])
        self.assertEqual(parts["report"]["adjudication"]["consensusChapters"], ["AAA 1", "AAA 2"])

    def test_draft_rejects_reused_response_and_duplicate_decision_keys(self):
        self._propose([[("exact", ["AAA 1:1"])]])
        root = self.profiles.parent
        args = dict(structure={"maxVerses": {"AAA": [1]}}, profile_id="example", abbreviation="EX",
                    language="en", schemes_dir=self.schemes, profiles_dir=self.profiles, proposals_dir=root)
        a, b = root / "AAA_1.worker_a.json", root / "AAA_1.worker_b.json"
        b.write_text('{"alignments": [], "alignments": []}')
        with self.assertRaisesRegex(ValueError, "Duplicate JSON field"):
            _load_pilot().run_pilot(**args)
        b.unlink()
        b.symlink_to(a)
        with self.assertRaisesRegex(ValueError, "independent worker"):
            _load_pilot().run_pilot(**args)

    def test_canonical_renumber_cross_book_and_subverse(self):
        result = self._propose([[("renumbered", ["AAA 1:4"]), ("renumbered", ["BBB 1:1"]),
                                 ("partial", ["AAA 2:1b"])]])
        rules = result["profile"]["mappingOverrides"]
        self.assertEqual([r["kind"] for r in rules], ["renumber", "cross_book", "partial"])
        self.assertEqual(rules[-1]["target"], "AAA 2:1b")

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
            self.assertEqual(profile["mappingOverrides"][0]["kind"], "merge")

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
