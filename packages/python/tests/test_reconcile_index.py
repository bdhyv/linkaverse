"""Offline reconciliation uses only structural profiles and extractor receipts."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/yvp"))
import index_audit as audit
import reconcile_index as reconcile
from profile_counts import chapter_overrides, compute_fingerprint


class ReconcileIndexTest(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.profiles = self.root / "profiles"
        self.drafts = self.root / "drafts"
        self.tasks = self.root / "tasks"
        for directory in (self.profiles, self.drafts, self.tasks):
            directory.mkdir()
        self.ledger = self.root / "ledger.json"
        self.base = {"AAA": [5, 6, 3], "BBB": [2]}
        self.observed = {"AAA": [5, 4]}
        self.profile = {
            "id": "yvp-1-old", "externalIds": {"youversion": 1}, "language": "en",
            "baseScheme": "sample", "canon": {"type": "custom", "books": ["AAA"]},
            "fingerprint": compute_fingerprint(self.observed),
            "bridges": ["AAA 2:4-6"],
            "omissions": [{"ref": "AAA 1:2", "reason": "editorial", "fallbackAnchor": "AAA 1:1-3"}],
            "mappingOverrides": [{"source": "AAA 2:6", "target": "BBB 1:2", "kind": "cross_book"}],
            "unmapped": [{"ref": "AAA 3", "reason": "unverified_structural_delta", "side": "parent"}],
        }
        for mod in (reconcile, audit):
            stack.enter_context(patch.object(mod, "scheme_maxima", return_value=self.base))
        stack.enter_context(patch("urllib.request.urlopen", side_effect=AssertionError("offline only")))
        self.save_registry()
        self.draft = self.drafts / "yvp-1-new.json"
        self.task = self.tasks / self.draft.name

    def save_registry(self, *more):
        profiles = [self.profile, *more]
        for p in profiles:
            (self.profiles / (p["id"] + ".json")).write_text(json.dumps(p))
        self.ledger.write_text(json.dumps(audit.discrepancies(profiles, {"sample": self.base})))

    def refresh(self, observed=None, **changes):
        observed = observed or self.observed
        draft = {
            "schemaVersion": "1.0.0", "id": self.draft.stem, "abbreviation": "NEW",
            "language": "en", "baseScheme": "sample", "externalIds": {"youversion": 1},
            "canon": {"type": "custom", "books": list(observed)},
            "maxVerseOverrides": chapter_overrides(observed, self.base),
            "fingerprint": compute_fingerprint(observed),
            "bridges": [], "omissions": [], "mappingOverrides": [], **changes,
        }
        packet = {
            "profileId": draft["id"], "youversionId": 1, "baseScheme": draft["baseScheme"],
            "language": draft["language"], "fingerprint": draft["fingerprint"],
            "prefilter": reconcile.prefilter_structure(
                {"maxVerses": observed, "bridges": draft["bridges"],
                 "skippedVerses": [o["ref"] for o in draft["omissions"]]},
                {"id": draft["baseScheme"], "maxVerses": self.base}),
        }
        self.draft.write_text(json.dumps(draft))
        self.task.write_text(json.dumps(packet))

    def report(self):
        def snapshot():
            return {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}

        before = snapshot()
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(reconcile.main(["--profiles-dir", str(self.profiles), "--ledger", str(self.ledger),
                                             "--drafts-dir", str(self.drafts)]), 0)
        self.assertEqual(before, snapshot())
        return json.loads(out.getvalue())

    def row(self):
        row, = self.report()["items"]
        return row

    def test_paired_renamed_draft_keeps_registry_markers_and_does_not_infer_a_repair(self):
        self.refresh()
        row = self.row()
        self.assertEqual(row["status"], "review_chapter_bounds")
        self.assertEqual(row["curatedCounts"], dict(bridges=1, omissions=1, mappingOverrides=1, unmapped=1))
        self.assertEqual(row["profile"], "yvp-1-old")
        self.assertEqual(row["drafts"], [self.draft.name])
        self.assertEqual(row["observed"], row["recorded"])
        self.assertEqual(row["terminalExtensions"], ["AAA 2:4-6"])
        self.assertFalse(row["recordedMatchesAdjusted"])
        self.assertEqual(row["decisionConflicts"], [])
        self.assertEqual(row["chapterDifferences"], [
            {"book": "AAA", "chapter": 3, "registry": 3, "observed": None}])

    def test_missing_and_ambiguous_are_explicit_and_do_not_hide_other_items(self):
        self.save_registry({**self.profile, "id": "yvp-2-alt", "externalIds": {"youversion": 2}})
        self.refresh()
        (self.drafts / "yvp-1-duplicate.json").write_text(self.draft.read_text())
        report = self.report()
        self.assertEqual(report["statusCounts"], {"ambiguous_drafts": 1, "missing_draft": 1})
        self.assertEqual([i["youversionId"] for i in report["items"]], [1, 2])
        self.assertEqual(report, self.report())

    def test_ledger_must_still_pin_both_digests(self):
        pinned = json.loads(self.ledger.read_text())
        for field in ("recorded", "reconstructed"):
            with self.subTest(field=field):
                row = {**pinned[self.profile["id"]], field: compute_fingerprint({})}
                self.ledger.write_text(json.dumps({self.profile["id"]: row}))
                with self.assertRaisesRegex(ValueError, "changed index discrepancy"):
                    reconcile.report(self.profiles, self.ledger, self.drafts, self.tasks)

    def test_draft_identity_bounds_and_fingerprint_checked_before_comparison(self):
        for changes in ({"id": "yvp-1-other"}, {"externalIds": {"youversion": True}},
                        {"language": "fr"}, {"abbreviation": "OTHER"}, {"baseScheme": "../bad"},
                        {"maxVerseOverrides": {"AAA": {"999999999": 0}}},
                        {"mappingOverrides": self.profile["mappingOverrides"]},
                        {"unmapped": self.profile["unmapped"]},
                        {"bridges": ["AAA 2:4-6"]}, {"bridges": ["AAA 2:1-3", "AAA 2:2-4"]},
                        {"omissions": [{"ref": "AAA 3:1", "reason": "editorial"}]}):
            with self.subTest(changes=changes):
                self.refresh(**changes)
                row = self.row()
                self.assertNotIn("observed", row)
                self.assertIn(row["status"], {"draft_identity_mismatch", "invalid_draft", "not_extractor_draft"})
        self.refresh(fingerprint=compute_fingerprint(self.base))
        self.assertEqual(self.row()["status"], "stale_draft_fingerprint")
        self.refresh()
        self.draft.write_text('{"id":"not-for-output",' + self.draft.read_text()[1:])
        self.assertEqual(self.row()["status"], "invalid_draft")

    def test_missing_or_stale_task_blocks_comparison_even_for_matching_counts(self):
        self.refresh()
        packet = json.loads(self.task.read_text())
        self.task.unlink()
        self.assertEqual(self.row()["status"], "missing_task")
        for change in ({"profileId": self.profile["id"]}, {"youversionId": True},
                       {"language": "fr"}, {"baseScheme": "other"},
                       {"fingerprint": compute_fingerprint(self.base)}, {"prefilter": {}}):
            self.task.write_text(json.dumps({**packet, **change}))
            row = self.row()
            self.assertNotIn("observed", row)
            self.assertIn(row["status"], {"task_identity_mismatch", "stale_prefilter"})

    def test_lost_decisions_are_located_on_the_correct_side(self):
        self.profile["unmapped"] += [
            {"ref": ref, "reason": "unverified_structural_delta"} for ref in ("AAA 3", "AAA 2:3-5")]
        self.save_registry()
        self.refresh({"AAA": [2, 0, 0, 1]})
        row = self.row()
        self.assertEqual(row["status"], "review_decisions")
        self.assertEqual(row["bridgeConflicts"], ["AAA 2:4-6"])
        self.assertEqual([(c["field"], c["index"], c.get("side")) for c in row["decisionConflicts"]],
                         [("omissions", 0, None), ("mappingOverrides", 0, None),
                          ("unmapped", 1, "source"), ("unmapped", 2, "source")])
        self.assertIn("AAA 1:1-3", row["decisionConflicts"][0]["reason"])

    def test_separate_review_routes_for_matches_new_markers_and_unexplained_changes(self):
        self.refresh({"AAA": [5, 4, 3]})
        self.assertEqual(self.row()["status"], "review_recorded_fingerprint")
        self.refresh({"AAA": [4, 4]})
        self.assertEqual(self.row()["status"], "review_unexplained_drift")
        self.refresh({"AAA": [5, 4], "BBB": [2]})
        self.assertEqual(self.row()["status"], "review_canon_or_base")
        self.refresh(bridges=["AAA 1:1-2"], omissions=[{"ref": "AAA 1:3", "reason": "editorial"}])
        row = self.row()
        self.assertEqual(row["status"], "review_decisions")
        self.assertEqual(row["newBridges"], ["AAA 1:1-2"])
        self.assertEqual(row["newOrChangedOmissions"], ["AAA 1:3"])

    def test_overlapping_registry_bridges_cannot_compete_for_an_adjustment(self):
        self.profile["bridges"].append("AAA 2:4-5")
        with self.assertRaisesRegex(ValueError, "overlapping"):
            audit.compare(self.profile, self.observed)

    def test_recorded_raw_and_reconstructed_adjusted_match_only_through_bridges(self):
        self.profile["maxVerseOverrides"] = {"AAA": {"3": 0}}
        self.save_registry()
        self.refresh()
        row = self.row()
        self.assertEqual(row["status"], "review_terminal_bridges")
        self.assertEqual(row["recorded"], row["observed"])
        self.assertEqual(row["reconstructed"], row["bridgeAdjusted"])
        self.assertNotEqual(row["recorded"], row["reconstructed"])
