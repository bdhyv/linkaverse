"""Offline, synthetic tests of primary-coordinate evidence in both formats."""

import importlib.util
import tempfile
import unittest
from pathlib import Path


TOOL = Path(__file__).resolve().parents[3] / "tools/extract_structure.py"
spec = importlib.util.spec_from_file_location("extract_structure", TOOL)
assert spec and spec.loader
extractor = importlib.util.module_from_spec(spec)
spec.loader.exec_module(extractor)


class TestStructuralInputs(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def extract(self, suffix, markup):
        path = self.root / f"test.{suffix}"
        path.write_text(markup, encoding="utf-8")
        try:
            return extractor.extract_structure(self.root)
        finally:
            path.unlink()

    def test_gaps_and_bridges_sort_numerically_without_requiring_marker_order(self):
        # Non-overlapping splits can straddle bridges, even within one verse.
        labels = ["12-13", "2b", "1b-2a", "1a", "0", "5a-5c", "5d"]
        usfm = r"\id AAA \c 10 \v 2 \c 2 " + " ".join(r"\v " + v for v in labels)
        usx = ('<usx version="2.5"><book code="AAA"/><chapter number="2"/>'
               + "".join(f'<verse number="{v}"/>' for v in reversed(labels))
               + '<chapter number="10"/><verse number="2"/></usx>')
        expected = {
            "maxVerses": {"AAA": [0, 13, 0, 0, 0, 0, 0, 0, 0, 2]},
            "skippedVerses": [f"AAA 2:{v}" for v in (3, 4, 6, 7, 8, 9, 10, 11)] + ["AAA 10:1"],
            "bridges": ["AAA 2:1b-2a", "AAA 2:5a-5c", "AAA 2:12-13"],
        }
        self.assertEqual(self.extract("usfm", usfm), expected)
        self.assertEqual(self.extract("usx", usx), expected)

    def test_ambiguous_or_invalid_verse_labels_fail_in_both_formats(self):
        for labels in [
            ("1", "1"), ("1a", "1a"), ("1b", "1"), ("1", "1a"),
            ("2-4", "2-4"), ("3", "2-4"), ("1-3", "3-5"), ("1-3a", "3a"),
            ("3b-4", "3a-3c"), ("3a-3c", "3b"), ("1", "1b-2"),
            ("2b-2a",), ("2-2",), ("2-2a",), ("2a-2",), ("2a-2a",),
            ("",), ("1,2",), ("1-",), ("1:2",), ("-1",), ("01",),
            ("1-2-3",), ("1-9999999999",), ("1-2placeholder",),
        ]:
            usfm = r"\id AAA \c 1 " + " ".join(r"\v " + v for v in labels)
            usx = ('<usx><book code="AAA"/><chapter number="1"/>'
                   + "".join(f'<verse number="{v}"/>' for v in labels) + "</usx>")
            for suffix, content in [("usfm", usfm), ("usx", usx)]:
                with self.subTest(labels=labels, suffix=suffix):
                    with self.assertRaisesRegex(ValueError, "verse"):
                        self.extract(suffix, content)

    def test_invalid_chapter_context_and_unbalanced_usfm(self):
        for markup in [
            r"\c 1 \v 1", r"\id AAA \v 1", r"\id AAA \c 1 \c 1",
            r"\id AAA \c 0", r"\id AAA \c 9999999999", r"\id AAA \c 1 \id BBB",
            r"\id AAA \c 1 \v1", r"\id AAA \c 1 \v 1 \c2 \v 2", r"\id AAA \c 1 \v-2",
            r"\id AAA \c 1 \v 1 \x* \v 2", r"\id AAA \c 1 \v 1 \f + \v 2",
            r"\id AAA \c 1 \v 1 \esb \v 2", r"\id AAA \c 1 \v 1 \va \v 2",
        ]:
            with self.subTest(markup=markup), self.assertRaises(ValueError):
                self.extract("sfm", markup)

    def test_usfm_paired_markers_resume_on_same_line(self):
        for name in ("f", "fe", "ef", "x", "ex", "ref", "fig", "ca", "va", "vp", "cat"):
            with self.subTest(name=name):
                markup = rf"\id AAA \c 1 \v 1 \{name} \v 90\{name}*\v 2"
                self.assertEqual(self.extract("usfm", markup)["maxVerses"], {"AAA": [2]})

    def test_xml_lookalikes_are_not_usx(self):
        with self.assertRaisesRegex(ValueError, "USX document"):
            self.extract("usx", '<data><book code="AAA"/><chapter number="1"/></data>')

    def test_usx_mismatched_or_orphan_milestones(self):
        for markup in [
            '<verse number="1"/>',
            '<chapter eid="AAA 1"/>',
            '<chapter number="1" sid="BBB 1"/>',
            '<chapter number="1"/><chapter eid="AAA 2"/>',
            '<chapter number="1"/><chapter eid="AAA 1"/><verse number="1"/>',
            '<chapter number="1"/><verse sid="AAA 1:2" number="1"/>',
            '<chapter number="1"/><verse sid="AAA 1:1"/>',
            '<chapter number="1"/><verse eid="AAA 1:1"/>',
            '<chapter number="1"/><verse number="1"/><verse eid="AAA 1:2"/>',
            '<chapter number="1"/><verse number="1"/><verse eid="AAA 1:1" sid="AAA 1:1"/>',
            '<chapter number="1"/><verse number="1"/><verse eid="AAA 1:1"/><verse eid="AAA 1:1"/>',
        ]:
            with self.subTest(markup=markup), self.assertRaises(ValueError):
                self.extract("usx", f'<usx><book code="AAA"/>{markup}</usx>')

    def test_no_numbered_chapters_is_not_a_structure(self):
        for suffix, markup in [("sfm", r"\id FRT"), ("usx", '<usx><book code="FRT"/></usx>')]:
            with self.subTest(suffix=suffix), self.assertRaisesRegex(ValueError, "no numbered chapters"):
                self.extract(suffix, markup)
