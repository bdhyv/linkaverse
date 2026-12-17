"""Check A/B attribution and ranking with small, independently specified profiles."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/yvp"))
from benchmark_profiles import benchmark, markdown
from linkaverse import LinkaverseEngine
from linkaverse.model import MappingRule, Omission, Scheme, TranslationProfile, UnmappedRule
from linkaverse.ref import parse_span


class BenchmarkTest(unittest.TestCase):
    def test_two_abstentions_are_not_an_improvement_over_base(self):
        base = Scheme("eng", "English", None, {"MAT": [2]}, ())
        profile = TranslationProfile(
            "yvp-1", "TEST", "en", "eng", "custom", frozenset({"MAT"}), {"MAT": {2: 1}},
            {}, (), (), unmapped=(UnmappedRule("MAT", "source", "unverified_structural_delta"),),
        )
        result = benchmark(LinkaverseEngine({"eng": base}, {"yvp-1": profile}))
        # Both MAT 2:1 and the MAT 1:2-2:1 window are unavailable to both arms.
        self.assertEqual(result["totals"]["baseRangeUnavailable"], 1)
        self.assertEqual(result["observed"]["matchingAbstentions"], 2)
        self.assertEqual(result["totals"]["changed"], 0)

    def test_printed_bridges_are_not_exempt_from_target_bounds(self):
        base = Scheme("eng", "English", None, {"MAT": [6, 3]}, ())
        profile = TranslationProfile(
            "yvp-1", "TEST", "en", "eng", "custom", frozenset({"MAT"}), {"MAT": {1: 5}},
            {}, (parse_span("MAT 1:5-6"),), (),
        )
        result = benchmark(LinkaverseEngine({"eng": base}, {"yvp-1": profile}))
        self.assertGreater(result["observed"]["leakedOutOfBoundsPoints"], 0)

    def test_target_markers_and_unresolved_extra_source_verse(self):
        base = Scheme("eng", "English", None, {"MAT": [6, 3]}, ())
        profile = TranslationProfile(
            "yvp-1", "TEST", "en", "eng", "custom", frozenset({"MAT"}), {"MAT": {1: 8}},
            {"MAT 1:2": Omission("MAT 1:2", "textual_variant")},
            (parse_span("MAT 1:3-4"),),
            (MappingRule(parse_span("MAT 1:7"), parse_span("MAT 2:1"), "renumber"),),
        )
        engine = LinkaverseEngine({"eng": base}, {"yvp-1": profile})
        r = benchmark(engine)
        self.assertEqual(r["totals"]["profiles"], 1)
        self.assertEqual(r["observed"]["recordedOmissionsCaught"], 1)
        self.assertEqual(r["observed"]["pointsReturningPrintedBridge"], 2)
        self.assertGreaterEqual(r["observed"]["changedChapterShiftProbes"], 2)
        self.assertEqual(r["remaining"], [{"book": "MAT", "chapter": 1, "direction": "fromProfile",
                         "profiles": 1, "outOfBoundsPoints": 1,
                         "example": {"profile": "yvp-1", "ref": "MAT 1:8"}}])
        self.assertEqual(sum(v["probes"] for v in r["byShape"].values()), r["totals"]["probes"])
        self.assertIn("MAT 1:8", markdown(r, 0))
