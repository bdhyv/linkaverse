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
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def build_bundle(schemes_dir: Path, profiles_dir: Path) -> dict[str, Any]:
    schemes: dict[str, Any] = {}
    for path in sorted(schemes_dir.glob("*.json")):
        raw = json.loads(path.read_text(encoding="utf-8"))
        schemes[raw["id"]] = {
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
        if raw.get("fingerprint"):
            entry["fp"] = raw["fingerprint"]
        profiles[raw["id"]] = entry

    return {
        "bundleVersion": "1.0.0",
        "schemes": schemes,
        "profiles": profiles,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=REPO_ROOT / "web/bundle.json",
        help="Output path for minified bundle JSON (default: web/bundle.json)",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify that --out matches the freshly built bundle without writing.",
    )
    args = parser.parse_args(argv)

    bundle = build_bundle(
        REPO_ROOT / "data/compiled/schemes",
        REPO_ROOT / "registry/profiles",
    )
    serialized = json.dumps(bundle, separators=(",", ":"), ensure_ascii=False) + "\n"
    raw_bytes = serialized.encode("utf-8")
    gz_bytes = gzip.compress(raw_bytes, compresslevel=9)

    if args.check:
        if not args.out.exists() or args.out.read_bytes() != raw_bytes:
            sys.stderr.write(
                f"Bundle out of date: run `python3 tools/build_bundle.py --out {args.out}`\n"
            )
            return 1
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
