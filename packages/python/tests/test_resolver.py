"""Unit tests and conformance runner for the Linkaverse Python resolver."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from linkaverse import LinkaverseEngine, parse_span
from linkaverse.cli import matches_fallback

REPO_ROOT = Path(__file__).resolve().parents[3]


class TestConformanceSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = LinkaverseEngine.from_directories()

    def test_v1_conformance_vectors(self) -> None:
        suite_dir = REPO_ROOT / "conformance/v1"
        suite_files = sorted(suite_dir.glob("*.json"))
        self.assertTrue(suite_files, "No conformance suite files found")
        for suite_file in suite_files:
            suite = json.loads(suite_file.read_text(encoding="utf-8"))
            for case in suite["cases"]:
                with self.subTest(case=case["id"]):
                    res = self.engine.resolve(
                        case["sourceRef"], case["source"], case["target"]
                    )
                    exp = case["expected"]
                    self.assertEqual(res.status, exp["status"])
                    self.assertEqual([t.format() for t in res.targets], exp["targets"])
                    self.assertTrue(matches_fallback(res, exp), (res.fallback, exp))

    def test_fallback_ref_and_footnote_are_independent_assertions(self):
        res = self.engine.resolve("MAT 18:11", "kjv-1769", "niv-2011")
        self.assertIsNotNone(res.fallback)
        detail = {"ref": res.fallback.ref, "inFootnote": res.fallback.in_footnote}
        self.assertTrue(matches_fallback(res, {"fallback": detail}))
        self.assertFalse(matches_fallback(res, {"fallbackRef": None, "fallback": detail}))
        self.assertFalse(matches_fallback(res, {"fallbackRef": detail["ref"],
                                                "fallback": {"ref": "AAA 1:1"}}))
        self.assertFalse(matches_fallback(res, {"fallback": {**detail, "inFootnote": not detail["inFootnote"]}}))

    def test_identity_resolution(self) -> None:
        res = self.engine.resolve("JHN 3:16", "eng", "eng")
        self.assertEqual(res.status, "exact")
        self.assertEqual([t.format() for t in res.targets], ["JHN 3:16"])

    def test_round_trip_psalm_and_malachi(self) -> None:
        for ref, src, dst in [
            ("PSA 22:31", "eng", "lxx"),
            ("PSA 51:1", "eng", "org"),
            ("MAL 4:1-6", "eng", "org"),
            ("JOL 2:28-32", "eng", "org"),
            ("ROM 16:25-27", "eng", "rso"),
        ]:
            with self.subTest(ref=ref, src=src, dst=dst):
                fwd = self.engine.resolve(ref, src, dst)
                self.assertEqual(len(fwd.targets), 1)
                back = self.engine.resolve(fwd.targets[0].format(), dst, src)
                self.assertEqual([t.format() for t in back.targets], [parse_span(ref).format()])

    def test_labeled_part_follows_whole_verse_renumbering(self) -> None:
        # Original NEH 10:2 is English NEH 10:1, so its first part is English 10:1a.
        profile = {
            "id": "test-part-carry", "abbreviation": "tpc", "language": "x", "baseScheme": "org",
            "canon": {"type": "protestant_66"},
            "mappingOverrides": [
                {"source": "NEH 10:1", "target": "NEH 10:2a", "kind": "partial"},
                {"source": "NEH 10:2", "target": "NEH 10:2b", "kind": "partial"},
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "test-part-carry.json").write_text(json.dumps(profile), encoding="utf-8")
            engine = LinkaverseEngine.from_directories(profiles_dir=Path(tmp))
        for ref, expected in [("NEH 10:1", ["NEH 10:1a"]), ("NEH 10:2", ["NEH 10:1b"])]:
            with self.subTest(ref=ref):
                res = engine.resolve(ref, "test-part-carry", "eng")
                self.assertEqual([t.format() for t in res.targets], expected)
        back = engine.resolve("NEH 10:1b", "eng", "test-part-carry")
        self.assertEqual([t.format() for t in back.targets], ["NEH 10:2"])

    def test_unmapped_precedence_and_bounds_integrity(self) -> None:
        from linkaverse.model import MappingRule, Scheme, TranslationProfile, UnmappedRule

        root = Scheme("org", "Original", None, {"EXO": [10, 10], "TOB": [5]}, ())
        child = Scheme(
            "vul",
            "Vulgate",
            "org",
            {"EXO": [10, 10], "TOB": [5]},
            (MappingRule(parse_span("EXO 1:5"), parse_span("EXO 2:5"), "renumber"),),
            unmapped=(
                UnmappedRule("EXO 1", "both", "recension_divergence"),
                UnmappedRule("TOB", "both", "recension_divergence"),
            ),
        )
        p_prot = TranslationProfile(
            "prot", "PROT", "en", "org", "protestant_66", frozenset({"EXO"}),
            {"EXO": {2: 3}}, {}, (parse_span("EXO 2:3-4"),), (),
            unmapped=(UnmappedRule("EXO 2:2", "both", "unverified_structural_delta"),),
        )
        eng = LinkaverseEngine({"org": root, "vul": child}, {"prot": p_prot})
        # Explicit rule beats chapter unmapped
        r_rule = eng.resolve("EXO 1:5", "vul", "org")
        self.assertEqual(r_rule.status, "renumbered")
        self.assertEqual([t.format() for t in r_rule.targets], ["EXO 2:5"])
        # Non-ruled verse in unmapped chapter abstains
        r_um = eng.resolve("EXO 1:1", "vul", "org")
        self.assertEqual(r_um.status, "unmapped")
        self.assertEqual(r_um.targets, ())
        # Absent canon beats upward unmapped when book is not in target canon
        r_canon = eng.resolve("TOB 1:1", "vul", "prot")
        self.assertEqual(r_canon.status, "absent_canon")
        # Target present canon returns unmapped
        r_tob_org = eng.resolve("TOB 1:1", "vul", "org")
        self.assertEqual(r_tob_org.status, "unmapped")
        # Profile-level span unmapped
        r_prof_um = eng.resolve("EXO 2:2", "org", "prot")
        self.assertEqual(r_prof_um.status, "unmapped")
        # Terminal bridge preserved above maxVerseOverrides (3), while 2:5 is dropped OOB
        r_br = eng.resolve("EXO 2:4", "org", "prot")
        self.assertEqual(r_br.status, "merged")
        self.assertEqual([t.format() for t in r_br.targets], ["EXO 2:3-4"])
        r_oob = eng.resolve("EXO 2:5", "org", "prot")
        self.assertEqual(r_oob.status, "unmapped")

    def test_parse_span_validation(self) -> None:
        with self.assertRaises(ValueError):
            parse_span("not a ref")
        with self.assertRaises(ValueError):
            parse_span("GEN 1:5-2")

    def test_youversion_numeric_id_lookup_and_resolution(self) -> None:
        self.assertEqual(self.engine.profile_id_for_youversion(59), "yvp-59-esv")
        self.assertEqual(self.engine.profile_id_for_youversion(116), "yvp-116-nlt")
        self.assertEqual(self.engine.profile_id_for_youversion(111), "yvp-111-niv11")
        # Collision precedence: canonical yvp-* profiles beat non-yvp aliases
        self.assertEqual(self.engine.profile_id_for_youversion(93), "yvp-93-lsg")
        self.assertEqual(self.engine.profile_id_for_youversion(3034), "yvp-3034-bsb")
        # Unknown and invalid IDs return None
        self.assertIsNone(self.engine.profile_id_for_youversion(0))
        self.assertIsNone(self.engine.profile_id_for_youversion(-5))
        self.assertIsNone(self.engine.profile_id_for_youversion(999999))
        self.assertIsNone(self.engine.profile_id_for_youversion(True))  # type: ignore[arg-type]

        rev = self.engine.resolve_youversion("REV 12:17", 59, 116)
        self.assertEqual(rev.source, "yvp-59-esv")
        self.assertEqual(rev.target, "yvp-116-nlt")
        self.assertEqual(rev.status, "split")
        self.assertEqual([t.format() for t in rev.targets], ["REV 12:17-18"])

        mat = self.engine.resolve_youversion("MAT 12:47", 116, 59)
        self.assertEqual(mat.status, "absent_textual_variant")
        self.assertEqual(mat.targets, ())
        self.assertIsNotNone(mat.fallback)
        assert mat.fallback is not None
        self.assertEqual(mat.fallback.ref, "MAT 12:46-48")
        self.assertTrue(mat.fallback.in_footnote)

        num = self.engine.resolve_youversion("NUM 1:20", 59, 116)
        self.assertEqual(num.status, "merged")
        self.assertEqual([t.format() for t in num.targets], ["NUM 1:20-21"])

        with self.assertRaises(KeyError):
            self.engine.resolve_youversion("JHN 3:16", 999999, 116)
        with self.assertRaises(KeyError):
            self.engine.resolve_youversion("JHN 3:16", 59, 0)


if __name__ == "__main__":
    unittest.main()
