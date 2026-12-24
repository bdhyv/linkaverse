"""Exercise the edition extractor and its prefilter handoff with synthetic markup."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


TOOLS = Path(__file__).resolve().parents[3] / "tools"
USFM = r"""\id GEN synthetic
\rem Example markers: \c 88 \v 99
\c 1 \ca 77\ca*
\p \v 0 placeholder \v 1a placeholder \v 1b placeholder
\v 3b-5a \va 42\va* placeholder
\c 3
\v 1 placeholder
"""
USX = """<usx version="3.0" xmlns="urn:example">
<book code="GEN" style="id">synthetic</book>
<chapter number="1" style="c" sid="GEN 1" altnumber="77"/>
<para style="p"><verse number="0" style="v"/>placeholder
<verse number="1a" style="v"/><verse number="1b" style="v"/>
<verse number="3b-5a" style="v" sid="GEN 1:3b-5a" pubnumber="42"/>placeholder
<verse eid="GEN 1:3b-5a"/></para><chapter eid="GEN 1"/>
<chapter number="3" style="c"/><para style="p"><verse number="1" style="v"/></para>
</usx>"""


class TestStructureExtractor(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def extract(self):
        return subprocess.run(
            [sys.executable, str(TOOLS / "extract_structure.py"), str(self.root)],
            capture_output=True, text=True,
        )

    def test_equivalent_usfm_and_usx_feed_the_prefilter(self):
        nested = self.root / "books"
        nested.mkdir()
        (self.root / "front.sfm").write_text(r"\id FRT")
        (self.root / "other.usfm").write_text(r"\id EXO \c 1 \v 1-2")
        for suffix, markup in [("USFM", USFM), ("usx", USX)]:
            with self.subTest(suffix=suffix):
                book = nested / f"one.{suffix}"
                book.write_text(markup, encoding="utf-8-sig")
                result = self.extract()
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), {
                    "maxVerses": {"EXO": [2], "GEN": [5, 0, 1]},
                    "skippedVerses": ["GEN 1:2"],
                    "bridges": ["EXO 1:1-2", "GEN 1:3b-5a"],
                })
                output = self.root / "structure.json"
                output.write_text(result.stdout)
                report = subprocess.check_output([
                    sys.executable, str(TOOLS / "swarm/prefilter.py"), "--structure", str(output)
                ], text=True)
                genesis = next(c for c in json.loads(report)["flaggedChapters"]
                               if (c["book"], c["chapter"]) == ("GEN", 1))
                self.assertIn("skipped_verse", genesis["reasons"])
                self.assertIn("bridged_verse", genesis["reasons"])
                book.unlink()

    def test_duplicate_books_produce_no_partial_output(self):
        (self.root / "one.usfm").write_text(USFM)
        (self.root / "two.usx").write_text(USX)
        result = self.extract()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("duplicate book GEN", result.stderr)
        self.assertIn("one.usfm", result.stderr)
        self.assertIn("two.usx", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_nested_non_structural_material_and_milestones_are_format_independent(self):
        usfm = r"""\id AAA
\rem \id ZZZ \v 70
\c 2 \ca \c 80\ca*
\p \v 1 \f + \ft \v 91
\c 70 \id BBB\f*\x - \xt \v 92\x*\v 3-4
\esb
\p \v 93 \f + \v 94\f*
\esbe
\fig \v 95\fig* \va \v 96\va* \vp \v 97\vp*
\v 6
\c 4
"""
        usx = """<usx version="3.0" xmlns="urn:usx" xmlns:ext="urn:other">
<book code="AAA"/>
<para style="rem"><book code="ZZZ"/><verse number="70"/></para>
<chapter number="2" sid="AAA 2" altnumber="80"/>
<para style="p"><verse number="1" sid="AAA 2:1"/>
<note style="f"><char style="ft"><verse number="91"/></char>
<chapter eid="AAA 2"/><book code="BBB"/></note>
<note style="x"><verse number="92"/></note><verse eid="AAA 2:1"/>
<verse number="3-4" sid="AAA 2:3-4"/><verse eid="AAA 2:3-4"/></para>
<sidebar><para><verse number="93"/><note><verse number="94"/></note></para></sidebar>
<para><figure><verse number="95"/></figure><char style="va"><verse number="96"/></char>
<ext:verse number="97"/><ext:data><verse number="98"/></ext:data>
<verse number="6" pubnumber="99"></verse></para>
<chapter eid="AAA 2"/><chapter number="4"/><chapter eid="AAA 4"/>
</usx>"""
        outputs = []
        for suffix, markup in [("sfm", usfm), ("USX", usx)]:
            path = self.root / f"book.{suffix}"
            path.write_text(markup, encoding="utf-8-sig")
            result = self.extract()
            self.assertEqual(result.returncode, 0, result.stderr)
            outputs.append(result.stdout)
            path.unlink()
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(json.loads(outputs[0]), {
            "maxVerses": {"AAA": [0, 6, 0, 0]},
            "skippedVerses": ["AAA 2:2", "AAA 2:5"],
            "bridges": ["AAA 2:3-4"],
        })

    def test_malformed_inputs_do_not_echo_source_content(self):
        for suffix, content in [("usfm", r"\id GEN \c 1 \v placeholder"),
                                ("usfm", r"\id GEN \c 1 \v 4-2"),
                                ("usfm", r"\id AAA \c 1 \v 1-2placeholder"),
                                ("usfm", r"\id AAA \c 1 \v 1 \f + placeholder"),
                                ("usx", '<?xml version="1.0" encoding="placeholder"?><usx/>'),
                                ("usx", '<usx><book code="AAA"/><chapter number="1" sid="placeholder"/></usx>'),
                                ("usx", "<usx>placeholder</wrong>")]:
            with self.subTest(content=content):
                path = self.root / f"one.{suffix}"
                path.write_text(content)
                result = self.extract()
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("placeholder", result.stderr)
                self.assertNotIn("Traceback", result.stderr)
                path.unlink()
