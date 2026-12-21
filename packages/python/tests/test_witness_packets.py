"""Exercise private packet handling with synthetic markup only."""

import contextlib
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/yvp"))
sys.path.insert(0, str(ROOT / "tools/swarm"))
import fetch_chapter_pair as fetch
import chapter_pilot
import prefilter
import witness_packets


class WitnessPacketTest(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        root = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.cache = root / ".cache"
        self.out = self.cache / "pair.json"
        self.args = ["--target-id", "5", "--anchor-id", "6", "--book", "aaa", "--chapters", "3"]
        stack.enter_context(patch.object(witness_packets, "ROOT", root))
        stack.enter_context(patch.dict(os.environ, YVP_APP_KEY="test-key"))
        self.api = stack.enter_context(patch.object(fetch, "fetch_passage_html", return_value={
            "content": '<span class="yv-v" v="1">private marker</span>'}))
        self.stdout = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.stderr = stack.enter_context(contextlib.redirect_stderr(io.StringIO()))

    def tearDown(self):
        for stream in (self.stdout, self.stderr):
            self.assertNotIn("private marker", stream.getvalue())
            self.assertNotIn("test-key", stream.getvalue())

    def test_must_supply_private_destination_before_fetch(self):
        self.cache.mkdir()
        outside = self.cache.parent / "outside"
        link = self.cache / "link"
        link.symlink_to(outside)
        for extra in ([], ["--out", str(outside)], ["--out", str(self.cache / "../outside")],
                      ["--out", str(self.cache)], ["--out", str(link)], ["--out", str(link / "pair")]):
            with self.subTest(extra=extra), self.assertRaises(SystemExit):
                fetch.main(self.args + extra)
        self.api.assert_not_called()
        self.assertFalse(outside.exists())

    def test_cache_root_cannot_redirect_writes(self):
        self.cache.symlink_to(self.cache.parent, target_is_directory=True)
        with self.assertRaises(SystemExit):
            fetch.main([*self.args, "--out", str(self.out)])
        self.api.assert_not_called()

    def test_only_ordered_positive_requests_for_distinct_editions(self):
        for option, value in (("--anchor-id", "5"), ("--anchor-id", "-1"), ("--book", "??"),
                              ("--chapters", "1,1"), ("--chapters", "3,2"), ("--chapters", "0"),
                              ("--anchor-chapters", "1,,2"), ("--anchor-book", "abcd")):
            with self.subTest(value=value), self.assertRaises(SystemExit):
                fetch.main([*self.args, option, value, "--out", str(self.out)])
        self.api.assert_not_called()
        self.assertFalse(self.cache.exists())

    def test_different_anchor_window_reaches_pilot_in_order(self):
        fetch.main([*self.args, "--anchor-book", "BBB", "--anchor-chapters", "1,2", "--out", str(self.out)])
        self.assertEqual([c.args[:2] for c in self.api.call_args_list], [(5, "AAA.3"), (6, "BBB.1"), (6, "BBB.2")])
        self.assertEqual(stat.S_IMODE(self.out.stat().st_mode), 0o600)
        pair = json.loads(self.out.read_text())
        self.assertEqual(pair["anchorChapters"], [1, 2])
        structure = {"maxVerses": {"AAA": [0, 0, 1]}}
        base = {"id": "sample", "maxVerses": {"BBB": [1, 1]}}
        summary, packet = chapter_pilot.prepare(pair, structure, base, "AAA", 3, prefilter)
        self.assertEqual(summary["anchorCount"], 2)
        self.assertEqual([v["ref"] for v in packet["anchorVerses"]], ["BBB 1:1", "BBB 2:1"])
        self.assertNotIn("private marker", json.dumps(summary))
        pair["anchorVerses"].reverse()
        with self.assertRaisesRegex(ValueError, "Unordered"):
            chapter_pilot.prepare(pair, structure, base, "AAA", 3, prefilter)
        pair["anchorVerses"].pop()
        with self.assertRaisesRegex(ValueError, "requested window"):
            chapter_pilot.prepare(pair, structure, base, "AAA", 3, prefilter)

    def test_incomplete_or_failed_fetch_preserves_existing_packet(self):
        self.cache.mkdir()
        self.out.write_text("prior")
        for failure in ({"content": ""}, {"content": "private marker"},
                        {"content": '<span class="yv-v" v="1-3">x</span><span class="yv-v" v="2">x</span>'},
                        HTTPError("unused", 403, "private marker", {}, None)):
            self.api.side_effect = [self.api.return_value, failure]
            with self.assertRaises(SystemExit):
                fetch.main([*self.args, "--anchor-book", "PSA", "--out", str(self.out)])
            self.assertEqual(self.out.read_text(), "prior")
        with self.assertRaises(TypeError):
            witness_packets.write_packet(self.out, {"invalid": object()})
        self.assertEqual(list(self.cache.iterdir()), [self.out])
        self.assertEqual(self.out.read_text(), "prior")
