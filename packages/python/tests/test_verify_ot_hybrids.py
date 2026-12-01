"""Unit tests for tools/yvp/verify_ot_hybrids.py."""

from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "tools" / "yvp"))

from verify_ot_hybrids import (  # noqa: E402
    build_override_rules,
    extract_ot_boundary_groups,
    find_candidates_for_profile,
    invert_rule,
)


class TestVerifyOtHybrids(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.eng = json.loads((REPO_ROOT / "data" / "compiled" / "schemes" / "eng.json").read_text("utf-8"))
        cls.org = json.loads((REPO_ROOT / "data" / "compiled" / "schemes" / "org.json").read_text("utf-8"))
        cls.groups = extract_ot_boundary_groups(cls.eng, cls.org)

    def test_extracts_closed_multi_chapter_groups_and_excludes_psalms(self) -> None:
        keys = {(g["book"], tuple(g["chapters"])) for g in self.groups}
        self.assertIn(("GEN", (31, 32)), keys)
        self.assertIn(("1KI", (4, 5)), keys)
        self.assertIn(("1CH", (5, 6)), keys)
        self.assertIn(("JOL", (2, 3, 4)), keys)
        self.assertIn(("MAL", (3, 4)), keys)
        self.assertFalse(any(g["book"] == "PSA" for g in self.groups))
        self.assertTrue(all(len(g["chapters"]) >= 2 for g in self.groups))

    def test_invert_rule_swaps_direction_and_split_merge(self) -> None:
        self.assertEqual(
            invert_rule({"source": "GEN 31:55", "target": "GEN 32:1", "kind": "renumber"}),
            {"source": "GEN 32:1", "target": "GEN 31:55", "kind": "renumber"},
        )
        self.assertEqual(
            invert_rule({"source": "PSA 51:0", "target": "PSA 51:1-2", "kind": "split"}),
            {"source": "PSA 51:1-2", "target": "PSA 51:0", "kind": "merge"},
        )

    def test_candidate_detection_and_override_generation(self) -> None:
        profile = {
            "id": "yvp-test-hybrid",
            "baseScheme": "org",
            "canon": {"type": "protestant_66"},
            "maxVerseOverrides": {"GEN": {"31": 55, "32": 32}},
            "mappingOverrides": [],
        }
        cands = find_candidates_for_profile(profile, self.groups, self.eng, self.org)
        self.assertEqual([(g["book"], g["chapters"]) for g in cands], [("GEN", [31, 32])])
        rules = build_override_rules(cands[0], "org")
        self.assertEqual(
            [(r["source"], r["target"], r["kind"]) for r in rules],
            [
                ("GEN 31:55", "GEN 32:1", "renumber"),
                ("GEN 32:1-32", "GEN 32:2-33", "parallel_range"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
