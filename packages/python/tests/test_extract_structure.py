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
        self.assertEqual(result.stdout, "")

    def test_malformed_inputs_do_not_echo_source_content(self):
        for suffix, content in [("usfm", r"\id GEN \c 1 \v placeholder"),
                                ("usfm", r"\id GEN \c 1 \v 4-2"),
                                ("usx", "<usx>placeholder</wrong>")]:
            with self.subTest(content=content):
                path = self.root / f"one.{suffix}"
                path.write_text(content)
                result = self.extract()
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("placeholder", result.stderr)
                path.unlink()
