"""Structural profile checks use different chapter tables on the two sides."""

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "packages/python"))
from profile_coordinates import OMISSION_REASONS, VALID_RULE_KINDS, checked_span, validate_coordinates


def rule(source, target, kind="renumber"):
    return {"source": source, "target": target, "kind": kind}


class ProfileCoordinateTest(unittest.TestCase):
    def setUp(self):
        self.source = {"AAA": [3, 0, 2], "BBB": [5]}
        self.parent = {"AAA": [2, 3], "CCC": [4]}
        self.omission = {"ref": "AAA 1:2", "reason": "textual_variant", "fallbackAnchor": "AAA 1:1-3"}

    def check(self, *rules, **other):
        validate_coordinates({"mappingOverrides": list(rules), **other}, self.source, self.parent)

    def test_labels_match_the_profile_schema_not_the_result_status_enum(self):
        props = json.loads((ROOT / "spec/schemas/translation-profile.schema.json").read_text())["properties"]
        self.assertEqual(VALID_RULE_KINDS, set(props["mappingOverrides"]["items"]["properties"]["kind"]["enum"]))
        self.assertEqual(OMISSION_REASONS, set(props["omissions"]["items"]["properties"]["reason"]["enum"]))
        for kind in ("renumbered", "merged", "exact", None):
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "mappingOverrides"):
                self.check(rule("AAA 1:1", "AAA 1:2", kind))

    def test_respects_edition_and_parent_canon_and_chapter_boundaries(self):
        self.check(rule("AAA 1:3", "AAA 2:3"), rule("BBB 1:5", "CCC 1:1", "cross_book"))
        for left, right in (("AAA 2:0", "AAA 1:1"), ("AAA 1:1", "AAA 1:3"),
                            ("CCC 1:1", "CCC 1:2"), ("BBB 1:1", "BBB 1:2"),
                            ("AAA 1:3-3:1", "AAA 2:1-2"), ("AAA 1:1", "AAA 2:4-3:1")):
            with self.subTest(left=left, right=right), self.assertRaisesRegex(ValueError, "Outside chapter"):
                self.check(rule(left, right))
        with self.assertRaisesRegex(ValueError, "cross_book"):
            self.check(rule("BBB 1:1", "CCC 1:1"))

    def test_rejects_ranges_the_resolver_cannot_index_losslessly(self):
        for ref in ("AAA 1:1a-1b", "AAA 1:1-1a", "AAA 0:0", "AAA 1:0-2:0"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                checked_span(ref, self.parent)
        with self.assertRaisesRegex(ValueError, "many-to-many"):
            self.check(rule("AAA 1:1-3", "AAA 1:1-2", "partial"))
        with self.assertRaisesRegex(ValueError, "non-bijective"):
            self.check(rule("AAA 1:1", "AAA 1:1-2"))
        self.check(rule("AAA 1:1", "AAA 1:1-2", "split"), rule("AAA 1:2-3", "AAA 2:1", "merge"))

    def test_checks_both_directions_but_allows_disjoint_subverses(self):
        a, b = rule("AAA 1:1a", "AAA 2:1a", "partial"), rule("AAA 1:1b", "AAA 2:1b", "partial")
        self.check(a, b)
        for extra in (a, rule("AAA 1:1", "AAA 2:3"), rule("AAA 1:3", "AAA 2:1"),
                      rule("AAA 1:2", "AAA 2:1a", "partial")):
            with self.subTest(extra=extra), self.assertRaisesRegex(ValueError, "Overlapping"):
                self.check(a, extra)

    def test_omissions_cannot_be_claimed_by_bridges_or_source_mappings(self):
        self.check(omissions=[self.omission])
        with self.assertRaisesRegex(ValueError, "bridge"):
            self.check(omissions=[self.omission], bridges=["AAA 1:1-2"])
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            self.check(rule("AAA 1:2a", "AAA 1:1", "partial"), omissions=[self.omission])
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            self.check(omissions=[self.omission, self.omission])
        self.check(rule("AAA 1:1-2", "AAA 2:1", "merge"), bridges=["AAA 1:1-2"])

    def test_omissions_and_fallbacks_use_the_edition_table(self):
        for change in ({"ref": "AAA 2:1"}, {"ref": "AAA 1:1-2"}, {"reason": "invalid"},
                       {"ref": "AAA 1:02"}, {"ref": "AAA 1:2-2"}, {"reason": []},
                       {"fallbackAnchor": "AAA 1:1-4"}, {"fallbackAnchor": "AAA 1:1-3:1"},
                       {"inFootnote": 1}):
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, r"omissions\[0\]"):
                self.check(omissions=[{**self.omission, **change}])
