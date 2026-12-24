#!/usr/bin/env python3
"""Check the committed v1 bytes and every resolver field in a fresh v2 bundle, offline."""

from __future__ import annotations

import json
import re
import sys
from copy import deepcopy
from pathlib import Path

if __package__:
    from .build_bundle import REPO_ROOT, build_bundle, bundle_bytes, check_fresh, compact_bundle, compare_json
else:
    from build_bundle import REPO_ROOT, build_bundle, bundle_bytes, check_fresh, compact_bundle, compare_json


def resolver_data(full: dict) -> dict:
    """Remove only the v1 metadata intentionally omitted by v2."""
    data = deepcopy(full)
    for profile in data["profiles"].values():
        profile.pop("name", None)
        profile.pop("fp", None)
        for omission in profile.get("om", []):
            omission.pop("note", None)
    for group, rules in (("schemes", "mappings"), ("profiles", "mo")):
        for row in data[group].values():
            for field in (rules, "um"):
                for item in row.get(field, []):
                    item.pop("n", None)
    return data


def expand_rule(row: list) -> dict:
    if len(row) == 3:
        source, target, kind = row
    elif len(row) in (7, 8):
        book, chapter, start, end, co, vo, kind = row[:7]
        if any(type(n) is not int for n in (chapter, start, end, co, vo)):
            raise ValueError("non-integer range coordinate or offset")
        source = f"{book} {chapter}:{start}"
        target = f"{row[7] if len(row) == 8 else book} {chapter + co}:{start + vo}"
        if start != end:
            source += f"-{end}"
            target += f"-{end + vo}"
    else:
        raise ValueError(f"invalid rule length {len(row)}")
    return {"s": source, "t": target, "k": kind}


def expand_overrides(pairs: list) -> dict:
    if len(pairs) % 2:
        raise ValueError("unpaired chapter delta")
    chapter = 0
    result = {}
    for delta, maximum in zip(pairs[::2], pairs[1::2]):
        if type(delta) is not int or delta <= 0:
            raise ValueError(f"invalid chapter delta {delta!r}")
        chapter += delta
        result[str(chapter)] = maximum
    return result


def expand_row(group: str, key: str, raw: dict, tables: dict) -> dict:
    """Independent reader for the v2 wire rules in docs/compact-bundle.md."""
    def lookup(name, index):
        pool = tables.get(name, [])
        if not isinstance(pool, list):
            raise ValueError(f"tables.{name} must be an array")
        if type(index) is not int or not 0 <= index < len(pool):
            raise ValueError(f"invalid tables.{name} index {index!r} (size {len(pool)})")
        return pool[index]

    row = {"id": key, **raw}
    if group == "schemes":
        row["maxVerses"] = {book: lookup("chapters", i) for book, i in raw["maxVerses"].items()}
        row["mappings"] = [expand_rule(lookup("rules", i)) for i in raw["mappings"]]
    else:
        row["canon"] = lookup("canons", raw["canon"])
        match = re.match(r"^yvp-([0-9]+)-", key)
        if "ext" not in raw and match:
            row["ext"] = {"youversion": int(match[1])}
        elif raw.get("ext") is None:
            row.pop("ext", None)
        if "mvo" in raw:
            row["mvo"] = {book: expand_overrides(lookup("overrides", i))
                          for book, i in lookup("mvo", raw["mvo"]).items()}
        if "br" in raw:
            row["br"] = [lookup("bridgeRefs", i) for i in lookup("br", raw["br"])]
        if "mo" in raw:
            row["mo"] = [expand_rule(lookup("rules", i)) for i in lookup("mo", raw["mo"])]
        if "om" in raw:
            row["om"] = lookup("om", raw["om"])
        if "um" in raw:
            row["um"] = lookup("um", raw["um"])
    if "um" in row:
        row["um"] = [{"r": item} if isinstance(item, str) else {"r": item[0], "s": item[1]}
                     for item in row["um"]]
    return row


def check_equivalent(full: dict, compact: dict) -> None:
    compare_json("1.0.0", full.get("bundleVersion"), "full.bundleVersion")
    compare_json("2.0.0", compact.get("bundleVersion"), "compact.bundleVersion")
    expected = resolver_data(full)
    for group in ("schemes", "profiles"):
        rows = compact[group]
        compare_json(dict.fromkeys(expected[group]), dict.fromkeys(rows), group)
        for key in sorted(rows):
            path = f"{group}.{key}"
            try:
                actual = expand_row(group, key, rows[key], compact["tables"])
            except (KeyError, IndexError, TypeError, AttributeError, ValueError) as exc:
                raise ValueError(f"{path}: invalid compact row: {exc}") from exc
            compare_json(expected[group][key], actual, path)


def check_bundles(root: Path = REPO_ROOT) -> tuple[int, int]:
    schemes = root / "data/compiled/schemes"
    profiles = root / "registry/profiles"
    full = build_bundle(schemes, profiles)
    for group, directory in (("schemes", schemes), ("profiles", profiles)):
        ids = {path.stem for path in directory.glob("*.json")}
        if not ids:
            raise ValueError(f"No {group} found in {directory}")
        compare_json(dict.fromkeys(ids), dict.fromkeys(full[group]), group)
    packed = bundle_bytes(full)
    check_fresh(root / "web/bundle.json", packed)
    # Compare actual JSON values, not Python objects shared by the two encoders.
    compact = bundle_bytes(compact_bundle(full))
    check_equivalent(json.loads(packed), json.loads(compact))
    return len(full["schemes"]), len(full["profiles"])


if __name__ == "__main__":
    try:
        schemes, profiles = check_bundles()
    except (OSError, KeyError, ValueError) as exc:
        sys.exit(f"Bundle check failed: {exc}")
    print(f"web/bundle.json current; compact parity OK: {schemes} schemes, {profiles} profiles.")
