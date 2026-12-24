"""Numeric notice evidence is scoped to one edition and one observed index."""

import json
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/swarm"))
import source_gaps
from linkaverse.ref import parse_span
from linkaverse.resolver import LinkaverseEngine
from marker_exceptions import replay
from profile_counts import compute_fingerprint
from review_plan import Campaign


class MarkerReceiptTest(unittest.TestCase):
    def setUp(self):
        self.table = {"AAA": [4, 0, 5, 1]}
        self.raw = {"AAA": [5, 1, 4, 1, 1]}
        self.profile = {
            "id": "yvp-9-test", "fingerprint": compute_fingerprint(self.table),
            "bridges": ["AAA 1:3-4", "AAA 3:4-5"],
            "unmapped": [{"ref": ref} for ref in ["AAA 1:1", "AAA 3:2-3", "AAA 4"]],
        }
        self.record = {
            "profile": self.profile["id"], "effective": self.profile["fingerprint"],
            "observed": compute_fingerprint(self.raw), "evidence": "docs/audits/test.md",
            "notice": ["AAA 1:1", "AAA 2:1-3", "AAA 5:1-8"],
            "punctuation": ["AAA 1:5"], "mixed": ["AAA 3:2-3"],
            "overlap": ["AAA 4:1", "AAA 4:1-9"],
        }

    def test_reverses_bridges_and_restores_missing_tail_without_changing_input(self):
        before = deepcopy(self.table)
        result = replay(self.profile, self.table, self.record)
        self.assertEqual(result["notices"], {("AAA", 2), ("AAA", 5)})
        self.assertEqual(result["holds"], {("AAA", n) for n in range(1, 6)})
        self.assertEqual(self.table, before)

    def test_rejects_stale_inconsistent_or_non_numeric_receipts(self):
        for change in ({"profile": "yvp-8-test"}, {"extra": "unexpected"}, {"effective": "stale"},
                       {"observed": "stale"}, {"notice": ["AAA 1:1"]}, {"notice": ["AAA 1:4-5"]},
                       {"notice": ["AAA 1:1", "AAA 1:1"]}, {"punctuation": ["AAA 1:6"]},
                       {"mixed": ["AAA 3:1-2"]}, {"mixed": ["AAA 3:6-7"]},
                       {"overlap": ["AAA 4:1"]}, {"overlap": ["AAA 4:1", "AAA 4:2-4"]},
                       {"punctuation": ["not a coordinate"]}, {"mixed": ["AAA 3:3-2"]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                replay(self.profile, self.table, {**self.record, **change})
        for rule in self.profile["unmapped"]:
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                weakened = deepcopy(self.profile)
                weakened["unmapped"].remove(rule)
                replay(weakened, self.table, self.record)

    def test_gap_report_only_recognizes_notices_at_the_reviewed_digest(self):
        # Single synthetic book with one known positive placeholder opening.
        base = {"id": "eng", "maxVerses": {"GEN": [31, 25]}}
        observed = {"GEN": [31, 1]}
        p = {"id": "yvp-9-test", "baseScheme": "eng", "language": "en",
             "canon": {"type": "custom", "books": ["GEN"]}, "externalIds": {"youversion": 9},
             "maxVerseOverrides": {"GEN": {"2": 0}}, "fingerprint": compute_fingerprint({"GEN": [31]})}
        campaign = Campaign([p], {"eng": base}, [], {}, {})
        record = {**self.record, "observed": compute_fingerprint(observed), "effective": p["fingerprint"],
                  "notice": ["GEN 2:1-25"], "mixed": [], "punctuation": [], "overlap": []}
        campaign.marker_receipts[p["id"]] = replay(p, {"GEN": [31]}, record)
        with TemporaryDirectory() as tmp:
            file = Path(tmp) / "yvp-9-test.json"
            for table, status in [(observed, "noticeOnly"), ({"GEN": [30, 1]}, "observedPresent"),
                                  ({"GEN": [31, 25]}, "observedPresent")]:
                file.write_text(json.dumps(table))
                result = source_gaps.report(campaign, indexes=Path(tmp))
                self.assertEqual(result["chaptersByStatus"], {status: 1})

    def test_tampuan_exceptions_abstain_in_both_directions(self):
        record = json.loads((ROOT / "data/yvp/marker-exceptions/yvp-2718-tpu.json").read_text())
        engine = LinkaverseEngine.from_directories()
        pid = record["profile"]
        # The index digest alone cannot detect deletion of an interior notice.
        for group, count in (("notice", 554), ("punctuation", 1), ("mixed", 2), ("overlap", 2)):
            self.assertEqual(len(record[group]), count)
            for ref in record[group]:
                span = parse_span(ref)
                for verse in range(span.start_verse, span.end_verse + 1):
                    point = f"{span.book} {span.start_chapter}:{verse}"
                    for source, target in ((pid, "eng"), ("eng", pid)):
                        result = engine.resolve(point, source, target)
                        self.assertEqual(result.status, "unmapped", (point, source, target))
                        self.assertFalse(result.targets, (point, source, target))

    def test_receipted_windows_are_never_automatic_anchors_or_targets(self):
        c = Campaign.load()
        self.assertIn("yvp-2718-tpu", c.marker_receipts)
        for pid, entry in c.marker_receipts.items():
            self.assertTrue(entry["holds"] <= c.excluded[pid])
            for item in c.items(profile=pid):
                if (item["book"], item["chapter"]) in entry["holds"]:
                    self.assertNotEqual(item["status"], "candidate")
