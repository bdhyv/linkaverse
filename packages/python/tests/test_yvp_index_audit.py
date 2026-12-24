"""Reconcile numeric tables only; the simulated API never returns passage content."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
import urllib.error
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/yvp"))
import index_audit as audit


class IndexAuditTest(unittest.TestCase):
    def setUp(self):
        self.base = {"AAA": [3, 6, 7], "BBB": [2]}
        self.table = {"AAA": [3, 6]}
        self.profile = {
            "id": "yvp-8-original", "externalIds": {"youversion": 8}, "baseScheme": "sample",
            "canon": {"type": "custom", "books": ["AAA"]},
            "maxVerseOverrides": {"AAA": {"3": 0}}, "bridges": ["AAA 2:4-6"],
            "fingerprint": audit.compute_fingerprint(self.table),
        }
        schemes = patch.object(audit, "scheme_maxima", return_value=self.base)
        schemes.start()
        self.addCleanup(schemes.stop)

    def drift(self, *profiles):
        return audit.discrepancies(profiles or [self.profile], {"sample": self.base})

    def test_drift_requires_both_receipts_and_removal_after_repair(self):
        self.assertEqual(self.drift(), {})
        self.profile["maxVerseOverrides"] = {}
        mismatch = self.drift()
        self.assertEqual(list(mismatch), ["yvp-8-original"])
        self.assertEqual(audit.check_baseline(mismatch, mismatch), [])
        self.assertTrue(audit.check_baseline(mismatch, {}))
        self.assertTrue(audit.check_baseline({}, mismatch))
        for change in ({"maxVerseOverrides": {"AAA": {"3": 1}}},
                       {"fingerprint": audit.compute_fingerprint({"AAA": [3]})}):
            self.assertTrue(audit.check_baseline(self.drift({**self.profile, **change}), mismatch))

    def test_canon_and_id_errors_cannot_hide_behind_matching_counts(self):
        for change in ({"id": "yvp-9-other"}, {"externalIds": {"youversion": True}},
                       {"canon": {"type": "custom", "books": ["AAA", "AAA"]}},
                       {"canon": {"type": "custom", "books": ["AAA", "ZZZ"]}},
                       {"maxVerseOverrides": {"BBB": {"1": 0}}},
                       {"maxVerseOverrides": {"AAA": {"03": 0}}},
                       {"maxVerseOverrides": {"AAA": {"3": False}}}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.drift({**self.profile, **change})
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.drift(self.profile, {**self.profile, "id": "yvp-8-renamed"})

    def test_terminal_bridge_is_explained_without_changing_observed_index(self):
        observed = {"AAA": [3, 4]}
        before = deepcopy(self.profile)
        result = audit.compare(self.profile, observed)
        self.assertFalse(result["recordedMatchesObserved"])
        self.assertTrue(result["recordedMatchesAdjusted"])
        self.assertTrue(result["registryMatchesAdjusted"])
        self.assertEqual(result["terminalExtensions"], ["AAA 2:4-6"])
        self.assertEqual(result["chapterDifferences"], [])
        self.assertEqual(self.profile, before)
        self.assertEqual(observed, {"AAA": [3, 4]})

    def test_internal_zero_and_missing_tail_are_distinct_from_missing_books(self):
        self.profile["maxVerseOverrides"] = {}
        self.profile["canon"]["books"].append("BBB")
        result = audit.compare(self.profile, {"AAA": [0, 5], "CCC": [1]})
        self.assertEqual(result["registryOnlyBooks"], ["BBB"])
        self.assertEqual(result["observedOnlyBooks"], ["CCC"])
        self.assertEqual(result["bridgeConflicts"], ["AAA 2:4-6"])
        self.assertEqual(result["terminalExtensions"], [])
        self.assertEqual(result["chapterDifferences"], [
            {"book": "AAA", "chapter": 1, "registry": 3, "observed": 0},
            {"book": "AAA", "chapter": 2, "registry": 6, "observed": 5},
            {"book": "AAA", "chapter": 3, "registry": 7, "observed": None},
        ])

    def test_conflicting_or_empty_index_never_assumed_to_be_a_correction(self):
        with self.assertRaises(ValueError):
            audit.compare(self.profile, {})
        book = {"id": "AAA", "chapters": [{"id": 1, "verses": [{"id": 3}]}]}
        for payload in ({"id": 9, "books": [book]}, {"books": [book, book]},
                        {"books": [{**book, "chapters": book["chapters"] * 2}]}):
            with self.subTest(payload=payload), patch.object(audit, "api_get", return_value=payload), \
                    self.assertRaises(ValueError):
                audit.fetch_index(8, "fixture")

    def test_whole_book_barrier_can_stop_transit_through_a_parent_without_that_book(self):
        observed = {**self.table, "CCC": [7]}
        for ref, side, rejected in (("CCC", "both", []), ("CCC", "parent", ["parent"]),
                                    ("CCC 1", "both", ["parent"]), ("CCC 1:1", "both", ["parent"]),
                                    ("DDD", "both", ["source", "parent"])):
            with self.subTest(ref=ref, side=side):
                profile = {"unmapped": [{"ref": ref, "side": side}]}
                errors = audit.decision_conflicts(profile, observed, self.base)
                self.assertEqual([e["side"] for e in errors], rejected)

    def run_cli(self, *flags, fails=False):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / "yvp-8-original.json"
            original = json.dumps(self.profile)
            path.write_text(original)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                args = ["--profiles-dir", tmp, *flags]
                if fails:
                    with self.assertRaises(SystemExit) as exc:
                        audit.main(args)
                    self.assertNotEqual(exc.exception.code, 0)
                    self.assertEqual(out.getvalue(), "")
                else:
                    self.assertEqual(audit.main(args), 0)
            self.assertEqual(list(directory.iterdir()), [path])
            self.assertEqual(path.read_text(), original)
            return err.getvalue() if fails else json.loads(out.getvalue())

    def test_default_is_offline_and_live_requires_scope_and_key(self):
        with patch.object(audit, "api_get") as api, patch.dict(os.environ, YVP_APP_KEY=""):
            self.assertEqual(self.run_cli()["items"], [])
            self.profile["maxVerseOverrides"] = {}
            self.assertEqual(self.run_cli()["discrepancyCount"], 1)
            for flags in (("--live",), ("--live", "--limit", "1"), ("--bible-id", "9")):
                self.run_cli(*flags, fails=True)
            api.assert_not_called()

    def test_comparison_accepts_renamed_draft_but_not_a_stale_or_wrong_receipt(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(audit, "api_get") as api:
            draft = Path(tmp) / "draft.json"
            draft.write_text(json.dumps({**self.profile, "id": "yvp-8-renamed"}))
            self.profile["maxVerseOverrides"] = {}
            row, = self.run_cli("--draft", str(draft))["items"]
            self.assertTrue(row["recordedMatchesObserved"])
            self.assertFalse(row["registryMatchesAdjusted"])
            self.assertEqual(row["chapterDifferences"][0]["chapter"], 3)
            self.run_cli("--draft", str(draft), "--bible-id", "9", fails=True)
            draft.write_text(json.dumps(self.profile))
            self.assertIn("fingerprint", self.run_cli("--draft", str(draft), fails=True))
            api.assert_not_called()

    def test_live_fetches_only_index_and_returns_structural_coordinates(self):
        payload = {"books": [{"id": "AAA", "chapters": [
            {"id": "1", "verses": [{"id": "3"}]}, {"id": "2", "verses": [{"id": "4"}]}]}]}
        with patch.dict(os.environ, YVP_APP_KEY="fixture"), patch.object(audit, "api_get", return_value=payload) as api:
            row, = self.run_cli("--live", "--bible-id", "8")["items"]
            api.assert_called_once_with("/v1/bibles/8/index", "fixture")
            self.assertTrue(row["registryMatchesAdjusted"])
            self.assertNotIn("fixture", json.dumps(row))
            api.side_effect = urllib.error.HTTPError("unused", 403, "private detail", {}, None)
            error = self.run_cli("--live", "--bible-id", "8", fails=True)
            self.assertIn("HTTP 403", error)
            self.assertNotIn("private detail", error)
