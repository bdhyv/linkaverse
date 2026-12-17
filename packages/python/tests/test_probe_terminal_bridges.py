"""Unit tests for tools/yvp/probe_terminal_bridges.py (zero network calls)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT / "tools/yvp"))

import probe_terminal_bridges as ptb  # noqa: E402


class TestProbeTerminalBridges(unittest.TestCase):
    def test_clears_truncation_when_terminal_bridge_covers_base_max_contiguously(self) -> None:
        html = (
            '<span class="yv-v" v="1"></span>a'
            '<span class="yv-v" v="2"></span>b'
            '<span class="yv-v" v="3" ev="5"></span>c'
        )
        res = ptb.analyze_chapter_html(html, "GEN", 36, index_max=3, base_max=5)
        self.assertEqual(res["observedMax"], 5)
        self.assertEqual(res["bridges"], ["GEN 36:3-5"])
        self.assertTrue(res["contiguous"])
        self.assertTrue(res["clearsTruncation"])

    def test_does_not_clear_truncation_when_internal_verse_is_missing(self) -> None:
        html = (
            '<span class="yv-v" v="1"></span>a'
            '<span class="yv-v" v="3" ev="5"></span>c'
        )
        res = ptb.analyze_chapter_html(html, "MAT", 18, index_max=3, base_max=5)
        self.assertEqual(res["observedMax"], 5)
        self.assertEqual(res["bridges"], ["MAT 18:3-5"])
        self.assertFalse(res["contiguous"])
        self.assertFalse(res["clearsTruncation"])

    def test_does_not_clear_truncation_when_html_max_still_below_base(self) -> None:
        html = (
            '<span class="yv-v" v="1"></span>a'
            '<span class="yv-v" v="2" ev="4"></span>b'
        )
        res = ptb.analyze_chapter_html(html, "GEN", 36, index_max=2, base_max=5)
        self.assertEqual(res["observedMax"], 4)
        self.assertEqual(res["bridges"], ["GEN 36:2-4"])
        self.assertFalse(res["clearsTruncation"])

    def test_deduplicates_repeated_paragraph_verse_spans(self) -> None:
        html = (
            '<span class="yv-v" v="1"></span>a'
            '<span class="yv-v" v="2" ev="3"></span>b'
            '<span class="yv-v" v="2" ev="3"></span>b2'
        )
        res = ptb.analyze_chapter_html(html, "RUT", 4, index_max=2, base_max=3)
        self.assertEqual(res["bridges"], ["RUT 4:2-3"])
        self.assertTrue(res["clearsTruncation"])

    def test_conflicting_marker_sequences_cannot_prove_a_bridge(self) -> None:
        for markers in (["1-2", "2-4"], ["1", "2", "2-4"], ["2", "1", "3-4"]):
            with self.subTest(markers=markers):
                html = "".join(f'<span class="yv-v" v="{v}"></span>' for v in markers)
                res = ptb.analyze_chapter_html(html, "GEN", 1, index_max=3, base_max=4)
                self.assertFalse(res["clearsTruncation"])
                self.assertEqual(res["bridges"], [])

    def test_index_must_match_the_terminal_marker_start(self) -> None:
        html = '<span class="yv-v" v="1"></span><span class="yv-v" v="2-4"></span>'
        res = ptb.analyze_chapter_html(html, "GEN", 1, index_max=3, base_max=4)
        self.assertTrue(res["contiguous"])
        self.assertFalse(res["clearsTruncation"])


if __name__ == "__main__":
    unittest.main()
