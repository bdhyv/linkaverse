"""Offline gap reconciliation against synthetic campaigns and numeric indexes."""

import contextlib
import io
import json
import os
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/swarm"))
import source_gaps as gaps
import witness_packets
from profile_counts import compute_fingerprint


BASE = {"id": "sample", "maxVerses": {"AAA": [6, 2, 3, 5, 4, 1], "BBB": [2, 3]}}
TABLE = {"AAA": [6, 0, 0, 5], "BBB": [2]}


def edition(bid, **changes):
    return {
        "id": f"yvp-{bid}-demo", "externalIds": {"youversion": bid}, "language": "en",
        "baseScheme": "sample", "canon": {"type": "custom", "books": ["AAA", "BBB"]},
        "maxVerseOverrides": {"AAA": {"2": 0, "3": 0, "5": 0, "6": 0}, "BBB": {"2": 0}},
        "bridges": ["AAA 1:4-6"], "fingerprint": compute_fingerprint(TABLE), **changes,
    }


def campaign(*profiles, reviews=None, disputes=None):
    return gaps.Campaign(profiles, {"sample": BASE}, [], reviews or {}, disputes or {})


class SourceGapTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)
        self.enter_patch(gaps.index_audit, "scheme_maxima", return_value=BASE["maxVerses"])
        self.api = self.enter_patch(gaps.index_audit, "api_get", side_effect=AssertionError("offline only"))

    def enter_patch(self, obj, name, **options):
        p = patch.object(obj, name, **options)
        self.addCleanup(p.stop)
        return p.start()

    def save(self, bid, table):
        path = self.directory / f"yvp-{bid}-demo.json"
        path.write_text(json.dumps(table), encoding="utf-8")
        return path

    def cli(self, c, *args, fails=False):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(gaps.Campaign, "load", return_value=c), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            if fails:
                with self.assertRaises(SystemExit) as exc:
                    gaps.main(args)
                self.assertNotEqual(exc.exception.code, 0)
                self.assertEqual(out.getvalue(), "")
                self.assertNotIn("private-input", err.getvalue())
                return
            self.assertEqual(gaps.main(args), 0)
        self.assertEqual(err.getvalue(), "")
        return json.loads(out.getvalue())

    def test_summary_and_paged_runs_follow_pending_assignments(self):
        profiles = [edition(2), edition(1)]
        c = campaign(*profiles)
        with patch.object(gaps, "read_index") as read:
            summary = self.cli(c)
            read.assert_not_called()
        self.assertNotIn("items", summary)
        self.assertEqual(summary["profilesByIndex"], {"notChecked": 2})
        self.assertEqual(summary["chaptersByStatus"], {"notChecked": 10})
        self.assertEqual((summary["profileBooks"], summary["runs"]), (4, 6))
        page = self.cli(c, "--profile", "yvp-1-demo", "--list", "--offset", "1", "--limit", "2")
        self.assertEqual((page["profiles"], page["runs"], page["profileChapters"]), (1, 3, 5))
        self.assertEqual([(r["book"], r["firstChapter"], r["lastChapter"]) for r in page["items"]],
                         [("AAA", 5, 6), ("BBB", 2, 2)])
        sig = next(c.items(profile="yvp-1-demo", chapter=("AAA", 2)))["chapterSignature"]
        held = campaign(*profiles, reviews={("yvp-1-demo", "AAA", 2): sig},
                        disputes={("yvp-1-demo", "AAA", 3): {"AAA 3:1"}})
        self.assertEqual(gaps.report(held)["profileChapters"], 8)

    def test_compare_once_per_available_edition_and_never_write(self):
        c = campaign(edition(1), edition(2), edition(3))
        before = deepcopy(c.profiles)
        self.save(1, TABLE)
        self.save(2, {**TABLE, "AAA": [4, 0, 0, 5]})
        files = {f: f.read_bytes() for f in self.directory.iterdir()}
        with patch.object(gaps.index_audit, "compare", wraps=gaps.index_audit.compare) as compare:
            result = self.cli(c, "--indexes", str(self.directory), "--list")
            self.assertEqual(compare.call_count, 2)
        self.assertEqual(result["profilesByIndex"], {"rawMatch": 1, "bridgeAdjustedMatch": 1, "missingTable": 1})
        self.assertEqual(result["chaptersByStatus"], {"confirmedAbsent": 10, "missingTable": 5})
        self.assertEqual(result["items"][3]["indexStatus"], "bridgeAdjustedMatch")
        self.assertEqual(c.profiles, before)
        self.assertEqual(files, {f: f.read_bytes() for f in self.directory.iterdir()})
        self.api.assert_not_called()

    def test_changed_receipt_reports_positive_conflict_missing_book_and_other_absences(self):
        c = campaign(edition(1))
        self.save(1, {"AAA": [6, 0, 7, 5]})
        result = gaps.report(c, indexes=self.directory, limit=3)
        self.assertEqual(result["profilesByIndex"], {"changedIndex": 1})
        self.assertEqual(result["chaptersByStatus"],
                         {"observedPresent": 1, "missingBook": 1, "unconfirmedAbsent": 3})
        self.assertEqual(result["missingProfileBooks"], 1)
        first = result["items"][0]
        self.assertEqual(first["byStatus"], {"unconfirmedAbsent": 1, "observedPresent": 1})
        self.assertEqual(first["presentExamples"], [{"chapter": 3, "maximum": 7}])

    def test_live_collection_is_scoped_create_only_and_replayable(self):
        c = campaign(edition(1), edition(2))
        c.catalog = {1: {"AAA", "BBB"}, 2: {"AAA", "BBB"}}
        dest = self.directory.resolve() / ".cache" / "indexes"
        with patch.object(witness_packets, "ROOT", self.directory.resolve()), \
                patch.dict(os.environ, YVP_APP_KEY="private-input"), \
                patch.object(gaps.index_audit, "fetch_index", return_value=TABLE) as fetch:
            for args in ([], ["--profile", "yvp-1-demo", "--all"], ["--all", "--list", "--limit", "0"]):
                self.cli(c, "--fetch", str(dest), *args, fails=True)
            self.cli(c, "--fetch", str(self.directory), "--all", fails=True)
            fetch.assert_not_called()
            result = self.cli(c, "--fetch", str(dest), "--profile", "yvp-2-demo")
            fetch.assert_called_once_with(2, "private-input")
            self.assertEqual(result["chaptersByStatus"], {"confirmedAbsent": 5})
            self.assertEqual(result, self.cli(c, "--indexes", str(dest), "--profile", "yvp-2-demo"))
            self.cli(c, "--fetch", str(dest), "--all", fails=True)
            self.assertEqual(fetch.call_count, 1)
            self.assertFalse((dest / "yvp-1-demo.json").exists())
            all_rows = self.cli(c, "--fetch", str(dest.parent / "new"), "--all")
            self.assertEqual(all_rows["chaptersByStatus"], {"confirmedAbsent": 10})
            self.assertEqual(fetch.call_count, 3)

    def test_live_invalid_counts_never_published(self):
        c = campaign(edition(1))
        c.catalog = {1: {"AAA", "BBB"}}
        dest = self.directory.resolve() / ".cache" / "indexes"
        with patch.object(witness_packets, "ROOT", self.directory.resolve()), \
                patch.dict(os.environ, YVP_APP_KEY="private-input"), \
                patch.object(gaps.index_audit, "fetch_index", return_value={"AAA": [False]}):
            self.cli(c, "--fetch", str(dest), "--all", fails=True)
            self.assertFalse(dest.exists())

    def test_neither_matching_registry_alone_nor_matching_raw_alone_confirms(self):
        incomplete = {"AAA": TABLE["AAA"]}
        c = campaign(edition(1, fingerprint=compute_fingerprint(incomplete)),
                     edition(2, fingerprint=compute_fingerprint(incomplete)))
        self.save(1, TABLE)
        self.save(2, incomplete)
        result = gaps.report(c, indexes=self.directory, limit=6)
        self.assertEqual(result["profilesByIndex"], {"changedIndex": 1, "rawMatch": 1})
        self.assertTrue(result["items"][0]["registryMatchesAdjusted"])
        self.assertFalse(result["items"][3]["registryMatchesAdjusted"])
        self.assertEqual(result["chaptersByStatus"], {"unconfirmedAbsent": 9, "missingBook": 1})

    def test_conflict_examples_are_bounded_without_truncating_counts(self):
        base = {"id": "sample", "maxVerses": {"AAA": [6] * 31, "BBB": [2]}}
        p = edition(1, maxVerseOverrides={"AAA": {str(i): 0 for i in range(2, 32)}},
                    fingerprint=compute_fingerprint({"AAA": [6], "BBB": [2]}))
        c = gaps.Campaign([p], {"sample": base}, [], {}, {})
        self.save(1, base["maxVerses"])
        with patch.object(gaps.index_audit, "scheme_maxima", return_value=base["maxVerses"]):
            result = gaps.report(c, indexes=self.directory, limit=1)
        self.assertEqual(result["chaptersByStatus"], {"observedPresent": 30})
        self.assertEqual(len(result["items"][0]["presentExamples"]), gaps.MAX_EXAMPLES)

    def test_invalid_tables_abort_even_beyond_page_without_echoing_input(self):
        c = campaign(edition(1), edition(2))
        self.save(1, TABLE)
        path = self.save(2, TABLE)
        invalid = [
            b'{"AAA":[2],"\\u0041AA":[3]}', b"private-input", b"\xff", b"[" * 3000,
            b" " * gaps.MAX_BYTES + b'{"AAA":[1]}',
        ]
        invalid.extend(json.dumps(value).encode() for value in (
            {}, [], edition(2), {"private-input": [1]}, {"aaA": [1]}, {"AAA": []}, {"AAA": [0]},
            {"AAA": [1, -1]}, {"AAA": [True]}, {"AAA": [1.0]}, {"AAA": ["private-input"]},
            {"AAA": [None]}, {"AAA": {"1": 2}}, {"AAA": [10000]}, {"AAA": [1] * 10000},
            {f"{i:03}": [1] for i in range(gaps.MAX_BOOKS + 1)},
        ))
        for i, data in enumerate(invalid):
            with self.subTest(case=i):
                path.write_bytes(data)
                self.cli(c, "--indexes", str(self.directory), "--list", "--limit", "1", fails=True)
        # Restricting scope must not read another edition's invalid file.
        result = self.cli(c, "--indexes", str(self.directory), "--profile", "yvp-1-demo")
        self.assertEqual(result["chaptersByStatus"], {"confirmedAbsent": 5})

    def test_bad_arguments_and_external_errors_do_not_echo_input(self):
        c = campaign(edition(1))
        for args in (("--profile", "private-input"), ("--indexes", str(self.directory / "private-input")),
                     ("--private-input",), ("--list", "--limit", "private-input"), ("--limit", "1"),
                     ("--list", "--limit", "0"), ("--list", "--limit", "101"), ("--list", "--offset", "-1")):
            with self.subTest(args=args):
                self.cli(c, *args, fails=True)
        self.save(1, TABLE)
        with patch.object(gaps.index_audit, "compare", side_effect=ValueError("private-input")):
            self.cli(c, "--indexes", str(self.directory), fails=True)
