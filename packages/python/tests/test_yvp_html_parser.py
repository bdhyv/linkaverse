from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

REPO_ROOT = Path(__file__).resolve().parents[3]


def _load_module(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestYvpHtmlBridgeParsing(unittest.TestCase):
    def test_extract_verse_blocks_handles_ev_bridges_and_single_verses(self) -> None:
        fcp = _load_module("fetch_chapter_pair", "tools/yvp/fetch_chapter_pair.py")
        html = (
            '<div class="p">'
            '<span class="yv-v" v="11"><span class="yv-vlbl">11</span>Alpha.</span>'
            '<span class="yv-v" ev="13" v="12"><span class="yv-vlbl">12-13</span>Beta gamma.</span>'
            "</div>"
        )
        blocks = fcp.extract_verse_blocks(html, "1CO", 5)
        self.assertEqual(
            blocks,
            [
                {"ref": "1CO 5:11", "text": "Alpha."},
                {"ref": "1CO 5:12-13", "text": "Beta gamma."},
            ],
        )

    def test_extract_profile_marker_parser_expands_ev_bridges(self) -> None:
        ext = _load_module("extract_profile", "tools/yvp/extract_profile.py")
        html = (
            '<span class="yv-v" v="22"><span class="yv-vlbl">22</span></span>'
            '<span class="yv-v" ev="24" v="23"><span class="yv-vlbl">23-24</span></span>'
            '<span class="yv-v" v="25" ev="27"><span class="yv-vlbl">25-27</span></span>'
            '<span class="yv-v" v="28-29"><span class="yv-vlbl">28-29</span></span>'
        )
        covered, bridges = ext.parse_yv_verse_markers(html)
        self.assertEqual(covered, {22, 23, 24, 25, 26, 27, 28, 29})
        self.assertEqual(bridges, ["23-24", "25-27", "28-29"])


if __name__ == "__main__":
    unittest.main()
