"""Unit tests for Linkaverse v1 passage link URI and JSON codec (spec/link-format.md)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "packages/python"))

from linkaverse import LinkaverseEngine, PassageLink, parse_link_dict, parse_link_uri


class TestPassageLinkCodec(unittest.TestCase):
    def test_canonical_round_trip_with_target(self) -> None:
        uri = "linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011"
        link = parse_link_uri(uri)
        self.assertEqual(link.version, 1)
        self.assertEqual(link.source, "kjv-1769")
        self.assertEqual(link.source_ref, "MAT 18:11")
        self.assertEqual(link.target, "niv-2011")
        self.assertEqual(link.to_uri(), uri)
        self.assertEqual(
            link.to_dict(),
            {
                "version": 1,
                "source": "kjv-1769",
                "sourceRef": "MAT 18:11",
                "target": "niv-2011",
            },
        )
        self.assertEqual(parse_link_dict(link.to_dict()), link)

    def test_round_trip_without_target_and_case_insensitive_scheme(self) -> None:
        link = parse_link_uri("LINKAVERSE:v1/org/PSA%2051%3A0")
        self.assertIsNone(link.target)
        self.assertEqual(link.to_uri(), "linkaverse:v1/org/PSA%2051%3A0")
        self.assertNotIn("target", link.to_dict())

    def test_ranges_and_subverses(self) -> None:
        for ref in ("PSA 51:0", "REV 13:1a", "MAL 4:1-6", "GEN 31:55-32:2"):
            link = PassageLink(source="eng", source_ref=ref)
            self.assertEqual(parse_link_uri(link.to_uri()), link)

    def test_spec_example_resolves_to_expected_fallback(self) -> None:
        engine = LinkaverseEngine.from_directories()
        link = parse_link_uri("linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011")
        res = engine.resolve(link.source_ref, link.source, link.target or link.source)
        self.assertEqual(res.status, "absent_textual_variant")
        self.assertEqual(res.targets, ())
        self.assertIsNotNone(res.fallback)
        assert res.fallback is not None
        self.assertEqual(res.fallback.ref, "MAT 18:10-12")

    def test_rejects_malformed_uris(self) -> None:
        bad = [
            "https://linkaverse.org/v1/eng/JHN%203%3A16",
            "linkaverse://v1/eng/JHN%203%3A16",
            "linkaverse:v2/eng/JHN%203%3A16",
            "linkaverse:v1/eng/JHN%203%3A16#frag",
            "linkaverse:v1/eng/JHN%203%3A16?target=",
            "linkaverse:v1/eng/JHN%203%3A16?target=org&target=lxx",
            "linkaverse:v1/eng/JHN%203%3A16?foo=bar",
            "linkaverse:v1/eng/JHN%203%3A16?",
            "linkaverse:v1/ENG/JHN%203%3A16",
            "linkaverse:v1/eng/JHN%2G3%3A16",
            "linkaverse:v1/eng/JHN%203%3A16-16",
        ]
        for uri in bad:
            with self.subTest(uri=uri):
                with self.assertRaises(ValueError):
                    parse_link_uri(uri)

    def test_rejects_malformed_dicts(self) -> None:
        bad = [
            {"version": 2, "source": "eng", "sourceRef": "JHN 3:16"},
            {"version": 1, "source": "eng", "sourceRef": "JHN 3:16", "target": None},
            {"version": 1, "source": "eng", "sourceRef": "JHN 3:16", "target": ""},
            {"version": 1, "source": "eng", "sourceRef": "JHN 3:16", "extra": 1},
            {"version": True, "source": "eng", "sourceRef": "JHN 3:16"},
        ]
        for payload in bad:
            with self.subTest(payload=payload):
                with self.assertRaises(ValueError):
                    parse_link_dict(payload)


if __name__ == "__main__":
    unittest.main()
