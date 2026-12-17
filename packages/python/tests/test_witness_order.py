"""Intentional transpositions require both a precise vector and current evidence."""

import json
import sys
import unittest
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import check_invariants as audit
import witness_order
from linkaverse.model import FallbackAnchor


class WitnessOrderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = audit.LinkaverseEngine.from_directories()
        with patch.object(cls.engine, "resolve", side_effect=AssertionError("circular proof")):
            cls.cases = witness_order.load_cases(ROOT, cls.engine)

    def test_every_pin_is_non_monotone_and_matches_its_literal_rules(self):
        self.assertEqual(len(self.cases), 94)
        for (src, dst, ref), expected in self.cases.items():
            with self.subTest(src=src, dst=dst, ref=ref):
                order = {b: i for i, b in enumerate(self.engine._nodes[dst].max_verses)}
                result = self.engine.resolve(ref, src, dst)
                self.assertEqual(audit.order_check(result, order, None), "target-order")
                self.assertEqual(audit.order_check(result, order, expected), "verified")

    def test_sorted_shortened_duplicate_and_downgraded_sequences_fail(self):
        key = ("rsc", "org", "ROM 14:25-15:1")
        src, dst, ref = key
        result = self.engine.resolve(ref, src, dst)
        first, second = result.targets
        for bad in (replace(result, targets=(second, first)), replace(result, targets=(first,)),
                    replace(result, targets=(first, first)), replace(result, status="partial"),
                    replace(result, fallback=FallbackAnchor("ROM 15:1", "footnote"))):
            self.assertEqual(audit.order_check(bad, {"ROM": 0}, self.cases[key]), "witness-order")

    def test_no_waiver_for_a_different_range_in_the_same_book(self):
        src, dst, ref = "lxx", "org", "EXO 21:15-18"
        result = self.engine.resolve(ref, src, dst)
        self.assertNotIn((src, dst, ref), self.cases)
        self.assertEqual(audit.order_check(result, {"EXO": 0}, None), "target-order")

    def test_inverse_subverse_moves_are_partial_and_keep_part_order(self):
        status, points = witness_order.declared_sequence(self.engine, "org", "lxx", "JER 49:34-36")
        self.assertEqual(status, "partial")
        self.assertEqual([p.format() for p in points],
                         ["JER 25:14", "JER 25:20", "JER 25:15", "JER 25:16"])

    def test_reopened_rejected_or_out_of_scope_decisions_do_not_count(self):
        original = json.loads((ROOT / "data/disputes/lxx/EXO-invariants.json").read_text())
        self.assertFalse(witness_order.active_decision(original, "lxx", "org", "DEU"))
        for field, value in (("status", "open"), ("decision", "dispute"),
                             ("history", [{"event": "reopened"}]),
                             ("resolution", {**original["resolution"], "actorType": "agent"})):
            self.assertFalse(witness_order.active_decision({**original, field: value}, "lxx", "org", "EXO"))
        for field, value in (("outcome", "rejected"), ("invariantWaiver", {"checks": ["round-trip"]})):
            record = deepcopy(original)
            accepted = next(a for a in record["alternativesConsidered"] if a["outcome"] == "accepted")
            accepted[field] = value
            self.assertFalse(witness_order.active_decision(record, "lxx", "org", "EXO"))

    def test_profile_must_have_its_own_cited_rule(self):
        profile = self.engine.profiles["web"]
        uncited = replace(profile, mapping_overrides=tuple(replace(r, note=None) for r in profile.mapping_overrides))
        with patch.dict(self.engine.profiles, {"web": uncited}):
            with self.assertRaisesRegex(ValueError, "missing active evidence"):
                witness_order.load_cases(ROOT, self.engine)

    def test_conflicting_literal_rule_cannot_inherit_a_pin(self):
        scheme = self.engine.schemes["rsc"]
        rule = next(r for r in scheme.mappings if r.source.format() == "ROM 14:24-26")
        duplicate = replace(scheme, mappings=scheme.mappings + (rule,))
        with patch.dict(self.engine.schemes, {"rsc": duplicate}):
            with self.assertRaisesRegex(ValueError, "Ambiguous rule"):
                witness_order.declared_sequence(self.engine, "rsc", "org", "ROM 14:25-15:1")
