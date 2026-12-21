"""Offline checks across the YVP structural probes and private packet reader."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/yvp"))

import extract_profile as extractor
import fetch_chapter_pair as pair
import probe_omissions_batch as omissions
import probe_terminal_bridges as terminal
import verify_nt_boundaries as nt
import verify_ot_hybrids as ot


def marker(value):
    return f'<span class="yv-v" v="{value}"></span>'


class MarkerParityTest(unittest.TestCase):
    def test_wrappers_notes_and_both_bridge_encodings(self):
        html = (
            "<!-- <span class='yv-v' v='99'/> -->"
            "<span data-class='yv-v' v='90'></span>"
            "<SPAN data-v='90' CLASS='extra yv-v' V='1' ev='1'/>A &amp; B"
            "<span class='meta yv-n'><span>ignore</span>ignore"
            "<span class='yv-v' v='90'/><span class='yv-vlbl'>[90]</span></span>"
            "<script>ignore</script><style>ignore</style>"
            "<span class='yv-v' v='1'>C</span>"
            "<span ev='3' class='yv-v extra' v='2' data-ev='99'>"
            "<span class='yv-vlbl extra'><b>2-3</b></span>D</span>"
            "<span class='yv-v' v='2-3' ev='3'/>E"
        )
        self.assertEqual(extractor.parse_yv_verse_markers(html), ({1, 2, 3}, ["2-3"]))
        self.assertEqual(omissions.parse_chapter_markers(html), ({1, 2, 3}, set(), ["2-3"]))
        self.assertEqual(nt.parse_chapter_spans(html), [("1", None), ("2", "3")])
        result = terminal.analyze_chapter_html(html, "GEN", 1, 2, 3)
        self.assertTrue(result["clearsTruncation"])
        self.assertEqual(result["bridges"], ["GEN 1:2-3"])
        self.assertEqual(pair.extract_verse_blocks(html, "GEN", 1), [
            {"ref": "GEN 1:1", "text": "A & B C"},
            {"ref": "GEN 1:2-3", "text": "D E"},
        ])

    def test_psalm_explicit_zero_takes_precedence(self):
        for prefix in ("A", "ignore" + marker(0) + "A"):
            html = prefix + marker(1) + "B"
            self.assertEqual(pair.extract_verse_blocks(html, "PSA", 1), [
                {"ref": "PSA 1:0", "text": "A"},
                {"ref": "PSA 1:1", "text": "B"},
            ])
        self.assertEqual(pair.extract_verse_blocks("A" + marker(1) + "B", "GEN", 1),
                         [{"ref": "GEN 1:1", "text": "B"}])

    def test_bracketed_placeholder_is_not_a_printed_witness(self):
        html = (marker(46) + "A" + marker(47)
                + "<span class='extra yv-vlbl'>[<span>47</span>]</span>"
                + marker(48) + "B")
        self.assertEqual(omissions.parse_chapter_markers(html), ({46, 48}, {47}, []))
        rows, bridges = extractor.diagnostic_markers("MAT", 12, html)
        self.assertEqual([(r["ref"], r["inFootnote"]) for r in rows], [("MAT 12:47", True)])
        self.assertEqual(bridges, [])
        self.assertEqual([b["ref"] for b in pair.extract_verse_blocks(html, "MAT", 12)],
                         ["MAT 12:46", "MAT 12:48"])
        with self.assertRaises(ValueError):
            nt.parse_chapter_spans(html)

    def test_missing_requires_two_printed_neighbors(self):
        for html in (marker(46), marker(48), marker("46-47") + marker(48),
                     marker(46) + "<span class='yv-vlbl'>[46]</span>" + marker(48)):
            self.assertEqual(extractor.diagnostic_markers("MAT", 12, html)[0], [])
        rows, _ = extractor.diagnostic_markers("MAT", 12, marker(46) + marker(48))
        self.assertEqual([(r["ref"], r["inFootnote"]) for r in rows], [("MAT 12:47", False)])

    def test_ambiguous_evidence_cannot_certify_a_chapter_or_leak_input(self):
        for invalid in (
            "<div class='yv-v' v='2'/>",
            "<span class='yv-v' v='2",
            "<span class='yv-v' data-v='2'/>",
            "<span class='yv-v' class='other' v='2'/>",
            "<span class='yv-v' v='2' v='3'/>",
            "<span class='yv-v' v='2-3' ev='4'/>",
            "<span class='yv-v' v='3' ev='2'/>",
            "<span class='yv-v' v='2' ev='999999999'/>",
            marker("private-value"), marker("2-2"), marker("3-2"),
            marker("2-4") + marker(1), marker(2) + marker("2-4"),
            marker("2-4") + "<span class='yv-vlbl'>[3]</span>",
            "<span class='yv-v' v='2-4'>", "</span>",
        ):
            with self.subTest(invalid=invalid):
                html = marker(1) + invalid + "private-value"
                for read in (extractor.parse_yv_verse_markers, omissions.parse_chapter_markers,
                             nt.parse_chapter_spans, lambda s: pair.extract_verse_blocks(s, "GEN", 1)):
                    with self.assertRaises(ValueError) as error:
                        read(html)
                    self.assertNotIn("private-value", str(error.exception))
                result = terminal.analyze_chapter_html(html, "GEN", 1, 2, 4)
                self.assertEqual(result["bridges"], [])
                self.assertFalse(result["clearsTruncation"])

    def test_nt_short_chapter_needs_the_whole_plain_sequence(self):
        self.assertTrue(nt._plain_chapter(nt.parse_chapter_spans(marker(1) + marker(2)), 2))
        for html in (marker(2), marker("1-2"), marker(1) + marker(2) + marker("3-4")):
            self.assertFalse(nt._plain_chapter(nt.parse_chapter_spans(html), 2))
        self.assertFalse(nt._find_terminal_bridge(nt.parse_chapter_spans(marker("1-2") + marker(3)), 1, 2))

    def test_ot_absence_needs_explicit_empty_content_or_not_found(self):
        for payload in ({}, [], {"content": None}, {"content": "<div/>"}, {"content": marker(1)}):
            with patch.object(ot, "api_get", return_value=payload):
                self.assertFalse(ot.verify_chapter_markers(1, "GEN", 1, 0, "")[0])
        with patch.object(ot, "api_get", return_value={"content": ""}):
            self.assertTrue(ot.verify_chapter_markers(1, "GEN", 1, 0, "")[0])
        for status in (400, 403, 404, 429, 500):
            with patch.object(ot, "api_get", side_effect=HTTPError("", status, "", {}, None)):
                self.assertEqual(ot.verify_chapter_markers(1, "GEN", 1, 0, "")[0], status == 404)
                self.assertFalse(ot.verify_chapter_markers(1, "GEN", 1, 1, "")[0])

    def test_ot_requires_contiguous_unbracketed_singletons(self):
        complete = marker(1) + marker(2)
        for html in (marker(2), marker("1-2"), complete + marker(1),
                     complete + "<span class='yv-vlbl'>[2]</span>", complete):
            with patch.object(ot, "api_get", return_value={"content": html}):
                self.assertEqual(ot.verify_chapter_markers(1, "GEN", 1, 2, "")[0], html == complete)
