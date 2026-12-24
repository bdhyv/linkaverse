#!/usr/bin/env python3
"""Build a compact client-side data bundle for browser, edge, and mobile runtimes.

Packs all compiled schemes (data/compiled/schemes/*.json) and translation profiles
(registry/profiles/*.json) into a single minified JSON bundle with zero Scripture
text, and reports raw and gzipped byte sizes.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import gzip
import json
import re
import reprlib
import shlex
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def build_bundle(schemes_dir: Path, profiles_dir: Path) -> dict[str, Any]:
    schemes: dict[str, Any] = {}
    for path in sorted(schemes_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        entry = {
            "id": raw["id"],
            "name": raw["name"],
            "basedOn": raw.get("basedOn"),
            "maxVerses": raw["maxVerses"],
            "mappings": [
                {
                    "s": r["source"],
                    "t": r["target"],
                    "k": r["kind"],
                    **({"n": r["note"]} if r.get("note") else {}),
                }
                for r in raw.get("mappings", [])
            ],
        }
        if raw.get("excludedVerses"):
            entry["ex"] = raw["excludedVerses"]
        if raw.get("absentInParent"):
            entry["ap"] = raw["absentInParent"]
        if raw.get("omittedParentVerses"):
            entry["op"] = raw["omittedParentVerses"]
        if raw.get("unmapped"):
            entry["um"] = [
                {
                    "r": u["ref"],
                    **({"s": u["side"]} if u.get("side", "both") != "both" else {}),
                    **({"n": u["note"]} if u.get("note") else {}),
                }
                for u in raw["unmapped"]
            ]
        schemes[raw["id"]] = entry

    profiles: dict[str, Any] = {}
    for path in sorted(profiles_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        entry: dict[str, Any] = {
            "id": raw["id"],
            "abbr": raw["abbreviation"],
            "name": raw["name"],
            "lang": raw["language"],
            "base": raw["baseScheme"],
            "canon": raw["canon"],
        }
        if raw.get("externalIds"):
            entry["ext"] = raw["externalIds"]
        if raw.get("maxVerseOverrides"):
            entry["mvo"] = raw["maxVerseOverrides"]
        if raw.get("omissions"):
            entry["om"] = raw["omissions"]
        if raw.get("bridges"):
            entry["br"] = raw["bridges"]
        if raw.get("mappingOverrides"):
            entry["mo"] = [
                {
                    "s": r["source"],
                    "t": r["target"],
                    "k": r["kind"],
                    **({"n": r["note"]} if r.get("note") else {}),
                }
                for r in raw["mappingOverrides"]
            ]
        if raw.get("unmapped"):
            entry["um"] = [
                {
                    "r": u["ref"],
                    **({"s": u["side"]} if u.get("side", "both") != "both" else {}),
                    **({"n": u["note"]} if u.get("note") else {}),
                }
                for u in raw["unmapped"]
            ]
        if raw.get("fingerprint"):
            entry["fp"] = raw["fingerprint"]
        profiles[raw["id"]] = entry

    return {
        "bundleVersion": "1.0.0",
        "schemes": schemes,
        "profiles": profiles,
    }


# Numeric rows render canonical decimal labels and omit repeated endpoints.
# Keep other spellings literal so decoding preserves the original references.
WHOLE_RANGE = re.compile(r"([A-Z0-9]{3}) (0|[1-9][0-9]*):(0|[1-9][0-9]*)(?:-(0|[1-9][0-9]*))?")


def compact_rule(rule):
    source = WHOLE_RANGE.fullmatch(rule["s"])
    target = WHOLE_RANGE.fullmatch(rule["t"])
    if source and target and rule["k"] in ("parallel_range", "cross_book", "renumber"):
        book, chapter, start, end = source.groups()
        other_book, other_chapter, other_start, other_end = target.groups()
        vs, ve = int(start), int(end or start)
        if (start != end and other_start != other_end
                and ve - vs == int(other_end or other_start) - int(other_start)):
            # book, chapter, vs, ve, chapter offset, verse offset, relation, optional target book
            row = [book, int(chapter), vs, ve, int(other_chapter) - int(chapter),
                   int(other_start) - vs, rule["k"]]
            if book != other_book:
                row.append(other_book)
            return row
    return [rule["s"], rule["t"], rule["k"]]


def compact_bundle(bundle):
    pools = {}
    indices = {}

    def intern(field, value):
        values = pools.setdefault(field, [])
        keys = indices.setdefault(field, {})
        key = json.dumps(value, separators=(",", ":"), sort_keys=True)
        if key not in keys:
            keys[key] = len(values)
            values.append(value)
        return keys[key]

    def rules(rows):
        return [intern("rules", compact_rule(rule)) for rule in rows]

    def compact_unmapped(rows):
        return [
            u["r"] if u.get("s", "both") == "both" else [u["r"], u["s"]]
            for u in rows
        ]

    schemes = {}
    for sid, s in bundle["schemes"].items():
        row = {"name": s["name"], "basedOn": s["basedOn"],
               "maxVerses": {b: intern("chapters", v) for b, v in s["maxVerses"].items()},
               "mappings": rules(s["mappings"])}
        for field in ("ex", "ap", "op"):
            if s.get(field):
                row[field] = s[field]
        if s.get("um"):
            row["um"] = compact_unmapped(s["um"])
        schemes[sid] = row
    profiles = {}
    for pid, p in bundle["profiles"].items():
        row = {k: p[k] for k in ("base", "abbr", "lang")}
        row["canon"] = intern("canons", p["canon"])
        if p.get("ext"):
            yvp = re.match(r"yvp-(\d+)-", pid)
            if not yvp or p["ext"] != {"youversion": int(yvp[1])}:
                row["ext"] = p["ext"]
        elif pid.startswith("yvp-"):
            row["ext"] = None
        for field in ("br", "om", "mvo", "mo", "um"):
            if field not in p:
                continue
            value = p[field]
            if field == "br":
                value = [intern("bridgeRefs", ref) for ref in value]
            elif field == "om":
                value = [{k: v for k, v in o.items() if k != "note"} for o in value]
            elif field == "mo":
                value = rules(value)
            elif field == "um":
                value = compact_unmapped(value)
            elif field == "mvo":
                books = {}
                for book, changes in value.items():
                    prior = 0
                    deltas = []
                    for ch in changes:
                        if not re.fullmatch(r"[1-9][0-9]*", ch):
                            raise ValueError(f"profiles.{pid}.mvo.{book}: cannot encode chapter key {ch!r} losslessly")
                    for chapter, maximum in sorted((int(ch), v) for ch, v in changes.items()):
                        deltas.extend([chapter - prior, maximum])
                        prior = chapter
                    books[book] = intern("overrides", deltas)
                value = books
            row[field] = intern(field, value)
        profiles[pid] = row
    return {"bundleVersion": "2.0.0", "tables": pools, "schemes": schemes, "profiles": profiles}


def bundle_bytes(bundle: dict) -> bytes:
    return (json.dumps(bundle, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def compare_json(expected, actual, path: str) -> None:
    """Fail at the first differing JSON path, including bool vs integer drift."""
    if type(expected) is not type(actual):
        raise ValueError(f"{path}: expected {type(expected).__name__}, got {type(actual).__name__}")
    if isinstance(expected, dict):
        if different := expected.keys() ^ actual.keys():
            key = min(different)
            raise ValueError(f"{path}.{key}: {'missing' if key in expected else 'unexpected'} key")
        for key in sorted(expected):
            compare_json(expected[key], actual[key], f"{path}.{key}")
    elif isinstance(expected, list):
        if len(expected) != len(actual):
            raise ValueError(f"{path}: expected {len(expected)} entries, got {len(actual)}")
        for index, (left, right) in enumerate(zip(expected, actual)):
            compare_json(left, right, f"{path}[{index}]")
    elif expected != actual:
        raise ValueError(f"{path}: expected {reprlib.repr(expected)}, got {reprlib.repr(actual)}")


def check_fresh(path: Path, expected: bytes, *, compact: bool = False) -> None:
    """Require exact output bytes, even if only display metadata or formatting changed."""
    try:
        actual = path.read_bytes()
        if actual == expected:
            return
        compare_json(json.loads(expected), json.loads(actual), "bundle")
        reason = "JSON formatting or key order differs"
    except (OSError, ValueError) as exc:
        reason = str(exc)
    command = f"python3 tools/build_bundle.py {'--compact ' if compact else ''}--out {shlex.quote(str(path))}"
    raise ValueError(f"Bundle out of date: {path}: {reason}\nRun `{command}`")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output path (default: web/bundle.json, or web/bundle.compact.json with --compact)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that --out matches the freshly built bundle without writing.",
    )
    parser.add_argument("--compact", action="store_true", help="Build the version 2 delta-encoded resolver bundle")
    args = parser.parse_args(argv)
    if args.out is None:
        args.out = REPO_ROOT / "web" / ("bundle.compact.json" if args.compact else "bundle.json")

    try:
        bundle = build_bundle(
            REPO_ROOT / "data/compiled/schemes",
            REPO_ROOT / "registry/profiles",
        )
        if args.compact:
            bundle = compact_bundle(bundle)
        raw_bytes = bundle_bytes(bundle)
        if args.check:
            check_fresh(args.out, raw_bytes, compact=args.compact)
    except (OSError, ValueError) as exc:
        sys.stderr.write(f"{exc}\n")
        return 1
    gz_bytes = gzip.compress(raw_bytes, compresslevel=9)

    if args.check:
        print(
            f"Bundle OK: {len(bundle['schemes'])} schemes, {len(bundle['profiles'])} profiles "
            f"({len(raw_bytes) / 1024:.1f} KB raw, {len(gz_bytes) / 1024:.1f} KB gzipped)."
        )
        return 0

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_bytes(raw_bytes)
    print(
        f"Wrote {args.out}: {len(bundle['schemes'])} schemes, {len(bundle['profiles'])} profiles "
        f"({len(raw_bytes) / 1024:.1f} KB raw, {len(gz_bytes) / 1024:.1f} KB gzipped)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
