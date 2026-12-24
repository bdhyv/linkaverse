"""Offline catalog gate and targeted corruptions of both bundle formats."""

import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from build_bundle import build_bundle, bundle_bytes, check_fresh, compact_bundle, compact_rule
from check_bundle import check_bundles, check_equivalent


def sample():
    return {
        "bundleVersion": "1.0.0",
        "schemes": {
            "base": {
                "id": "base", "name": "Base", "basedOn": None,
                "maxVerses": {"AAA": [4, 6], "BBB": [4]},
                "mappings": [
                    {"s": "AAA 2:3-5", "t": "BBB 1:0-2", "k": "cross_book", "n": "audit"},
                    {"s": "AAA 1:1a", "t": "AAA 1:2b", "k": "partial"},
                ],
                "ex": ["AAA 1:4"], "ap": ["AAA 1:3"], "op": ["BBB 1:4"],
                "um": [{"r": "BBB 1:3", "s": "parent", "n": "audit"}],
            },
        },
        "profiles": {
            "yvp-9-demo": {
                "id": "yvp-9-demo", "name": "Demo", "fp": "test", "abbr": "D", "lang": "en",
                "base": "base", "canon": {"type": "custom", "books": ["AAA", "BBB"]},
                "ext": {"youversion": 9}, "mvo": {"AAA": {"10": 0, "2": 8}},
                "br": ["AAA 1:1-2"], "um": [{"r": "BBB"}, {"r": "AAA 2:6", "s": "source", "n": "audit"}],
                "mo": [{"s": "AAA 2:7-8", "t": "AAA 2:6", "k": "merge", "n": "audit"}],
                "om": [{"ref": "AAA 2:2", "reason": "editorial", "fallbackAnchor": "AAA 2:1-3",
                        "inFootnote": False, "note": "audit"}],
            },
        },
    }


class BundleTest(unittest.TestCase):
    def test_committed_full_is_current_and_all_compact_rows_match(self):
        check_bundles(ROOT)

    def test_gate_detects_source_changes_and_silently_overwritten_ids(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            schemes, profiles = root / "data/compiled/schemes", root / "registry/profiles"
            for directory in (schemes, profiles, root / "web"):
                directory.mkdir(parents=True)
            scheme = {"id": "base", "name": "Base", "maxVerses": {"AAA": [3]}}
            profile = {"id": "demo", "name": "Demo", "abbreviation": "D", "language": "en",
                       "baseScheme": "base", "canon": {"type": "custom", "books": ["AAA"]}}
            (schemes / "base.json").write_bytes(bundle_bytes(scheme))
            (profiles / "demo.json").write_bytes(bundle_bytes(profile))
            packed = root / "web/bundle.json"
            packed.write_bytes(bundle_bytes(build_bundle(schemes, profiles)))
            check_bundles(root)
            (profiles / "duplicate.json").write_bytes(bundle_bytes(profile))
            with self.assertRaisesRegex(ValueError, "profiles.duplicate: missing"):
                check_bundles(root)
            (profiles / "duplicate.json").write_bytes(bundle_bytes(dict(profile, id="duplicate")))
            with self.assertRaisesRegex(ValueError, "Bundle out of date.*profiles.duplicate"):
                check_bundles(root)

    def test_freshness_reports_the_field_or_format_and_never_writes(self):
        full = sample()
        expected = bundle_bytes(full)
        full["profiles"]["yvp-9-demo"]["name"] = "Stale"
        with TemporaryDirectory() as temp:
            path = Path(temp) / "bundle.json"
            with self.assertRaisesRegex(ValueError, "tools/build_bundle.py"):
                check_fresh(path, expected)
            self.assertFalse(path.exists())
            for stale, message in ((bundle_bytes(full), "profiles.yvp-9-demo.name"),
                                   (expected.rstrip(), "formatting"), (b"{", "line 1")):
                with self.subTest(message=message):
                    path.write_bytes(stale)
                    with self.assertRaisesRegex(ValueError, message):
                        check_fresh(path, expected)
                    self.assertEqual(path.read_bytes(), stale)

    def test_wire_forms_and_external_id_presence(self):
        for ext in (None, {"youversion": 9}, {"youversion": 8}, {"youversion": 9, "dbl": "demo"}):
            with self.subTest(ext=ext):
                full = sample()
                profile = full["profiles"]["yvp-9-demo"]
                if ext is None:
                    del profile["ext"]
                else:
                    profile["ext"] = ext
                wire = compact_bundle(full)
                self.assertEqual(wire["tables"]["overrides"], [[2, 8, 8, 0]])
                self.assertEqual(wire["tables"]["rules"][0], ["AAA", 2, 3, 5, -1, -3, "cross_book", "BBB"])
                self.assertEqual(wire["tables"]["rules"][1], ["AAA 1:1a", "AAA 1:2b", "partial"])
                check_equivalent(full, wire)

    def test_noncanonical_spelling_uses_literal_form(self):
        for source, target in (("AAA 01:1", "AAA 2:2"), ("AAA 1:1", "AAA 2:02"),
                               ("AAA 1:1-1", "AAA 2:2"), ("AAA 1:1", "AAA 2:2-2")):
            with self.subTest(source=source, target=target):
                rule = {"s": source, "t": target, "k": "renumber"}
                self.assertEqual(compact_rule(rule), [source, target, "renumber"])

    def test_chapter_keys_cannot_silently_collapse(self):
        full = sample()
        full["profiles"]["yvp-9-demo"]["mvo"]["AAA"]["02"] = 3
        with self.assertRaisesRegex(ValueError, "yvp-9-demo.mvo.AAA.*02"):
            compact_bundle(full)

    def test_compact_drift_identifies_the_affected_row_and_field(self):
        full = sample()
        wire = bundle_bytes(compact_bundle(full))
        for keys, value, message in (
            (("tables", "chapters", 0, 0), 7, r"schemes.base.maxVerses.AAA\[0\]"),
            (("tables", "rules", 0, 5), 2, r"schemes.base.mappings\[0\].t"),
            (("schemes", "base", "mappings"), [1, 0], r"base.mappings\[0\]"),
            (("schemes", "base", "um", 0, 1), "source", r"base.um\[0\].s"),
            (("schemes", "base", "op"), [], "base.op"),
            (("tables", "overrides", 0, 3), 1, "yvp-9-demo.mvo.AAA.10"),
            (("tables", "overrides", 0), [2], "yvp-9-demo.*unpaired"),
            (("tables", "bridgeRefs", 0), "AAA 1:2-3", r"yvp-9-demo.br\[0\]"),
            (("tables", "om", 0, 0, "inFootnote"), 0, r"yvp-9-demo.om\[0\].inFootnote"),
            (("tables", "om", 0, 0, "fallbackAnchor"), "AAA 2:1", "fallbackAnchor"),
            (("tables", "um", 0, 1, 1), "parent", r"yvp-9-demo.um\[1\].s"),
            (("tables", "mo", 0, 0), -1, "yvp-9-demo.*rules index -1"),
            (("profiles", "yvp-9-demo", "canon"), False, "yvp-9-demo.*canons index"),
            (("profiles", "yvp-9-demo", "ext"), None, "yvp-9-demo.ext"),
            (("profiles",), {}, "profiles.yvp-9-demo: missing"),
            (("schemes", "extra"), {}, "schemes.extra: unexpected"),
        ):
            with self.subTest(keys=keys):
                broken = row = json.loads(wire)
                for key in keys[:-1]:
                    row = row[key]
                row[keys[-1]] = value
                with self.assertRaisesRegex(ValueError, message):
                    check_equivalent(full, broken)
