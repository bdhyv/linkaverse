"""Offline tests for terminal bridge normalization and the YVP profile writers."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/yvp"))
import bridge_bounds as bounds
import extract_profile
import probe_omissions_batch
import probe_terminal_bridges
import verify_nt_boundaries
from profile_counts import chapter_overrides


class BridgeBoundsTest(unittest.TestCase):
    def test_partial_book_round_trip_keeps_gaps_and_extra_chapters(self):
        base = {"AAA": [1, 2, 3, 4, 0, 6], "BBB": [1], "CCC": [4]}
        observed = {"AAA": [1, 0, 3], "BBB": [1, 2], "DDD": [0, 4]}
        changes = chapter_overrides(observed, base)
        self.assertEqual(changes, {"AAA": {"2": 0, "4": 0, "6": 0},
                                   "BBB": {"2": 2}, "DDD": {"1": 0, "2": 4}})
        profile = {"canon": {"type": "custom", "books": list(observed)},
                   "maxVerseOverrides": changes}
        self.assertEqual(bounds.reconstruct_profile_max_verses(profile, base), observed)
        self.assertEqual(base["AAA"], [1, 2, 3, 4, 0, 6])

    def test_malformed_counts_do_not_mask_a_whole_book(self):
        for counts in ([], [-1], [True], [None], ["1"]):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                chapter_overrides({"AAA": counts}, {"AAA": [3, 4]})

    def setUp(self):
        self.base = {"GEN": [5, 7, 9], "EXO": [8]}
        self.profile = {
            "canon": {"type": "custom", "books": ["GEN"]},
            "maxVerseOverrides": {"GEN": {"1": 3, "2": 4, "3": 6}},
            "bridges": ["GEN 1:3-5", "GEN 2:4-6", "GEN 3:1-2"],
            "fingerprint": bounds.compute_fingerprint({"GEN": [3, 4, 6]}),
        }

    def test_only_terminal_limits_change_and_fingerprint_uses_edition_canon(self):
        changes = bounds.normalize_profile(self.profile, self.base)
        self.assertEqual(changes, {("GEN", 1): 5, ("GEN", 2): 6})
        self.assertEqual(self.profile["maxVerseOverrides"], {"GEN": {"2": 6, "3": 6}})
        self.assertEqual(self.profile["fingerprint"], bounds.compute_fingerprint({"GEN": [5, 6, 6]}))
        self.assertEqual(self.base["GEN"], [5, 7, 9])
        self.assertEqual(bounds.normalize_profile(self.profile, self.base), {})

    def test_bridge_can_exceed_inherited_maximum_without_inventing_a_mapping(self):
        profile = {"bridges": ["GEN 1:5-6"], "mappingOverrides": []}
        bounds.normalize_profile(profile, self.base)
        self.assertEqual(profile["maxVerseOverrides"], {"GEN": {"1": 6}})
        self.assertEqual(profile["mappingOverrides"], [])

    def test_keep_source_fingerprint_when_sparse_table_cannot_reproduce_it(self):
        digest = bounds.compute_fingerprint({"GEN": [3, 4]})
        self.profile["fingerprint"] = digest
        bounds.normalize_profile(self.profile, self.base)
        self.assertEqual(self.profile["fingerprint"], digest)

    def test_no_inference_from_a_short_count_alone(self):
        self.profile["bridges"] = []
        original = deepcopy(self.profile)
        self.assertEqual(bounds.normalize_profile(self.profile, self.base), {})
        self.assertEqual(self.profile, original)

    def test_superscription_is_valid_only_in_an_existing_chapter(self):
        self.assertEqual(bounds.terminal_extensions(["PSA 1:0-1"], {"PSA": [3]}), {})
        with self.assertRaises(ValueError):
            bounds.terminal_extensions(["PSA 1:0-1"], {"PSA": [0]})

    def test_reject_conflicts_before_applying_any_changes(self):
        for invalid in ("GEN 1:2-3", "GEN 2:6-7", "GEN 3:5-7", "GEN 3:7-9",
                        "GEN 3:4-4", "GEN 3:3-2", "GEN 4:1-3", "EXO 1:2-3",
                        "GEN 0:1-2", "GEN 2:1-3:1", "GEN 1:3-5"):
            with self.subTest(invalid=invalid):
                profile = deepcopy(self.profile)
                profile["bridges"].append(invalid)
                original = deepcopy(profile)
                with self.assertRaises(ValueError):
                    bounds.normalize_profile(profile, self.base)
                self.assertEqual(profile, original)


class ProfileWriterTest(unittest.TestCase):
    def test_restored_joel_profiles_reproduce_their_index(self):
        for suffix in ("44-ces1613", "49-da1871", "75-htb", "131-ost", "916-nub", "1111-skb", "1573-bbb"):
            with self.subTest(profile=suffix):
                profile = json.loads((ROOT / f"registry/profiles/yvp-{suffix}.json").read_text())
                maxima = bounds.reconstruct_profile_max_verses(profile, bounds.scheme_maxima(profile["baseScheme"]))
                self.assertEqual(len(maxima["JOL"]), 3)
                self.assertEqual(bounds.compute_fingerprint(maxima), profile["fingerprint"])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.path = self.directory / "yvp-999-test.json"
        self.profile = {
            "id": self.path.stem, "abbreviation": "TEST", "language": "test",
            "externalIds": {"youversion": 999}, "baseScheme": "eng",
            "canon": {"type": "custom", "books": ["1CO", "MAT"]},
            "maxVerseOverrides": {"1CO": {"5": 12}, "MAT": {"17": 26}},
            "bridges": [], "omissions": [], "mappingOverrides": [],
        }
        self.base = bounds.scheme_maxima("eng")
        self.profile["fingerprint"] = bounds.compute_fingerprint(
            bounds.reconstruct_profile_max_verses(self.profile, self.base))
        self.write()

    def write(self):
        self.path.write_text(json.dumps(self.profile), encoding="utf-8")

    def check_repair(self, bridge, unchanged):
        result = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertEqual(result["bridges"], [bridge])
        self.assertEqual(result["maxVerseOverrides"], unchanged)
        self.assertEqual(result["mappingOverrides"], [])
        self.assertEqual(result["fingerprint"], bounds.compute_fingerprint(
            bounds.reconstruct_profile_max_verses(result, self.base)))

    def test_nt_boundary_writer_and_dry_run(self):
        with patch.object(verify_nt_boundaries, "fetch_chapter_spans", return_value=[("12", "13")]):
            verify_nt_boundaries.verify_profile(self.path, "", dry_run=True)
            self.assertEqual(json.loads(self.path.read_text()), self.profile)
            verify_nt_boundaries.verify_profile(self.path, "", dry_run=False)
        self.check_repair("1CO 5:12-13", {"MAT": {"17": 26}})

    def test_omission_probe_updates_limit_with_bridge(self):
        marker = '<span class="yv-v" v="26-27"></span>'
        with patch.object(probe_omissions_batch, "fetch_html",
                          side_effect=lambda bid, book, ch, key: marker if ch == 17 else None):
            probe_omissions_batch.probe_profile(self.path, "", dry_run=False)
        self.check_repair("MAT 17:26-27", {"1CO": {"5": 12}})

    def test_omission_probe_preserves_curated_records_on_conflicting_bridge(self):
        self.profile["omissions"] = [{"ref": "MAT 17:21", "reason": "editorial"}]
        self.write()
        original = self.path.read_bytes()
        html = "<span class='yv-v' v='20-21'/>"
        with patch.object(probe_omissions_batch, "fetch_html",
                          side_effect=lambda bid, book, ch, key: html if ch == 17 else None):
            for dry in (True, False):
                with self.assertRaisesRegex(ValueError, "omitted verse"):
                    probe_omissions_batch.probe_profile(self.path, "", dry_run=dry)
                self.assertEqual(self.path.read_bytes(), original)

    def test_extraction_does_not_publish_a_bad_omission_or_task(self):
        task = self.directory / "task.json"
        index = {"books": [{"id": "MAT", "chapters": [{"id": "17", "verses": [{"id": "20"}]}]}]}
        with patch.dict(os.environ, YVP_APP_KEY="fixture"), \
                patch.object(extract_profile, "api_get", return_value=index), \
                patch.object(extract_profile, "probe_critical_text_omissions",
                             return_value=([{"ref": "MAT 17:21", "reason": "editorial"}], [])):
            with self.assertRaisesRegex(ValueError, "Outside chapter bounds"):
                extract_profile.main(["--bible-id", "100", "--probe-omissions", "--out-profile",
                                      str(self.path), "--task-out", str(task)])
        self.assertFalse(task.exists())
        self.assertEqual(json.loads(self.path.read_text()), self.profile)

    def test_terminal_probe_does_not_write_a_bridge_across_a_gap(self):
        marker = '<span class="yv-v" v="12" ev="13"></span>'
        with patch.dict(os.environ, YVP_APP_KEY="fixture"), contextlib.redirect_stdout(io.StringIO()), \
                patch.object(probe_terminal_bridges, "fetch_chapter_html", return_value=marker):
            probe_terminal_bridges.main(["--profiles-dir", str(self.directory), "--chapters", "1CO:5",
                                         "--apply"])
        self.assertEqual(json.loads(self.path.read_text()), self.profile)

    def test_fresh_extraction_hashes_and_prefilters_the_observed_table(self):
        task = self.directory / "task.json"
        index = {"books": [{"id": "MAT", "chapters": [{"id": "17", "verses": [{"id": "26"}]}]}]}
        with patch.dict(os.environ, YVP_APP_KEY="fixture"), contextlib.redirect_stdout(io.StringIO()), \
                patch.object(extract_profile, "api_get", return_value=index), \
                patch.object(extract_profile, "probe_critical_text_omissions",
                             return_value=([], ["MAT 17:26-27"])):
            extract_profile.main(["--bible-id", "100", "--probe-omissions", "--out-profile",
                                  str(self.path), "--task-out", str(task)])
        result = json.loads(self.path.read_text())
        self.assertEqual(result["fingerprint"], bounds.compute_fingerprint({"MAT": [0] * 16 + [27]}))
        self.assertEqual(bounds.reconstruct_profile_max_verses(
            result, bounds.scheme_maxima(result["baseScheme"])), {"MAT": [0] * 16 + [27]})
        flags = json.loads(task.read_text())["prefilter"]["flaggedChapters"]
        self.assertEqual(flags[-1]["targetMax"], 27)
        self.assertIn("bridged_verse", flags[-1]["reasons"])

    def test_offline_repair_checks_before_writing_and_is_idempotent(self):
        self.profile["bridges"] = ["1CO 5:12-13"]
        self.write()
        args = ["--profiles-dir", str(self.directory)]
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(bounds.main(args), 1)
            self.assertEqual(json.loads(self.path.read_text()), self.profile)
            self.assertEqual(bounds.main([*args, "--apply"]), 0)
            self.assertEqual(bounds.main(args), 0)
        self.check_repair("1CO 5:12-13", {"MAT": {"17": 26}})

    def test_conflict_in_later_profile_aborts_batch_before_first_write(self):
        self.profile["bridges"] = ["1CO 5:12-13"]
        self.write()
        other = self.directory / "yvp-999-z.json"
        other.write_text(json.dumps({**self.profile, "id": other.stem, "bridges": ["1CO 5:11-13"]}))
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit) as raised:
                bounds.main(["--profiles-dir", str(self.directory), "--apply"])
        self.assertEqual(raised.exception.code, 2)
        self.assertIn(other.name, err.getvalue())
        self.assertEqual(json.loads(self.path.read_text()), self.profile)
