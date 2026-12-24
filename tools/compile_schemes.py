#!/usr/bin/env python3
"""Compile Linkaverse canonical scheme JSON files from upstream + curated patches.

Reads Copenhagen Alliance standard mappings (cached under .cache/copenhagen-alliance/)
and applies atomic patch files from data/patches/<scheme>/*.json to emit clean,
schema-conformant JSON files under data/compiled/schemes/<scheme>.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

UPSTREAM_RAW_BASE = (
    "https://raw.githubusercontent.com/nida-institute/versification/master/"
    "versification-mappings/standard-mappings"
)
SCHEME_META = {
    "org": ("Original (BHS / UBS GNT / Catholic DC)", None),
    "eng": ("English Standard", "org"),
    "lxx": ("Septuagint (LXX)", "org"),
    "vul": ("Latin Vulgate", "org"),
    "rsc": ("Russian Synodal (Canonical)", "org"),
    "rso": ("Russian Synodal (Orthodox)", "org"),
    "ethiopian_custom": ("Ethiopian Orthodox Custom", "org"),
}

SPAN_RE = re.compile(
    r"^(?P<book>[A-Z0-9]{3})\s+"
    r"(?P<ch>\d+):(?P<v1>\d+)(?P<p1>[a-z]+)?"
    r"(?:-(?:(?P<ch2>\d+):)?(?P<v2>\d+)(?P<p2>[a-z]+)?)?$"
)


def fetch_upstream(name: str, cache_dir: Path) -> dict[str, Any]:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = cache_dir / f"{name}.json"
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8"))
    url = f"{UPSTREAM_RAW_BASE}/{name}.json"
    with urllib.request.urlopen(url, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
    cached.write_text(raw, encoding="utf-8")
    return json.loads(raw)


def infer_rule_kind(src: str, dst: str) -> str:
    ms = SPAN_RE.match(src.strip())
    md = SPAN_RE.match(dst.strip())
    if not ms or not md:
        return "renumber"
    if ms.group("book") != md.group("book"):
        return "cross_book"
    if ms.group("p1") or ms.group("p2") or md.group("p1") or md.group("p2"):
        return "partial"
    sv1 = int(ms.group("v1"))
    sv2 = int(ms.group("v2")) if ms.group("v2") else sv1
    dv1 = int(md.group("v1"))
    dv2 = int(md.group("v2")) if md.group("v2") else dv1
    slen = sv2 - sv1 + 1
    dlen = dv2 - dv1 + 1
    if slen == 1 and dlen == 1:
        return "renumber"
    if slen == dlen:
        return "parallel_range"
    if slen < dlen:
        return "split"
    return "merge"


def compile_scheme(
    scheme_id: str,
    upstream: dict[str, Any],
    patches_dir: Path,
) -> dict[str, Any]:
    name, based_on = SCHEME_META[scheme_id]
    sources: list[dict[str, str]] = [
        {
            "name": f"Copenhagen Alliance standard-mappings/{scheme_id}.json",
            "url": f"https://github.com/nida-institute/versification/blob/master/versification-mappings/standard-mappings/{scheme_id}.json",
            "license": "CC-BY-SA-4.0",
        }
    ]

    # Normalize maxVerses to integers
    max_verses: dict[str, list[int]] = {}
    for book, counts in upstream.get("maxVerses", {}).items():
        max_verses[book] = [int(c) for c in counts]

    # Collect patches sequentially so later patches can supersede earlier patch rules
    remove_keys: set[str] = set()
    removed_books: set[str] = set()
    added_rules: list[dict[str, Any]] = []
    excluded_verses: list[str] = list(upstream.get("excludedVerses", []))
    absent_in_parent: list[str] = []
    omitted_parent_verses: list[str] = []
    unmapped_entries: list[dict[str, Any]] = []
    seen_unmapped: set[tuple[str, str]] = set()
    scheme_patch_dir = patches_dir / scheme_id
    if scheme_patch_dir.exists():
        for patch_file in sorted(scheme_patch_dir.glob("*.json")):
            patch = json.loads(patch_file.read_text(encoding="utf-8"))
            if patch.get("scheme") != scheme_id:
                raise ValueError(f"Patch {patch_file} scheme mismatch: {patch.get('scheme')}")
            patch_removed_books = set(patch.get("removeBooks", []))
            for book in patch.get("removeBooks", []):
                if book not in max_verses:
                    raise ValueError(f"{patch_file}: removeBooks references absent book {book}")
                max_verses.pop(book)
            if patch_removed_books:
                removed_books.update(patch_removed_books)
                added_rules = [
                    r for r in added_rules
                    if r["source"].strip().split()[0] not in patch_removed_books
                ]
            for book, counts in patch.get("replaceMaxVerses", {}).items():
                if book not in max_verses or not isinstance(counts, list) or not counts:
                    raise ValueError(f"{patch_file}: expected chapter maxima for an existing book")
                if any(type(n) is not int or n < 1 for n in counts):
                    raise ValueError(f"{patch_file}: invalid chapter maximum for {book}")
                max_verses[book] = counts
            patch_removes = {k.strip() for k in patch.get("remove", [])}
            remove_keys.update(patch_removes)
            if patch_removes:
                added_rules = [
                    r for r in added_rules if r["source"].strip() not in patch_removes
                ]
            added_rules.extend(patch.get("add", []))
            for ref in patch.get("excludedVerses", []):
                norm = ref.strip()
                if norm and norm not in excluded_verses:
                    excluded_verses.append(norm)
            for ref in patch.get("absentInParent", []):
                norm = ref.strip()
                if norm and norm not in absent_in_parent:
                    absent_in_parent.append(norm)
            for ref in patch.get("omittedParentVerses", []):
                norm = ref.strip()
                if norm and norm not in omitted_parent_verses:
                    omitted_parent_verses.append(norm)
            for item in patch.get("unmapped", []):
                ref = item["ref"].strip()
                side = item.get("side", "both")
                key = (ref, side)
                if ref and key not in seen_unmapped:
                    seen_unmapped.add(key)
                    entry_u: dict[str, Any] = {
                        "ref": ref,
                        "reason": item["reason"],
                    }
                    if side != "both":
                        entry_u["side"] = side
                    if item.get("note"):
                        entry_u["note"] = item["note"]
                    unmapped_entries.append(entry_u)
            for src_note in patch.get("sources", []):
                sources.append(
                    {
                        "name": f"Linkaverse patch ({patch_file.name}): {src_note}",
                        "license": "CC-BY-4.0",
                    }
                )

    mappings: list[dict[str, Any]] = []
    if based_on is None:
        unreviewed = set(upstream.get("mappedVerses", {})) - remove_keys
        if unreviewed or added_rules:
            raise ValueError(f"{scheme_id}: root has no parent; review outgoing mappings in a root patch")
    else:
        for src_raw, dst_raw in upstream.get("mappedVerses", {}).items():
            if src_raw in remove_keys or src_raw.strip().split()[0] in removed_books:
                continue
            mappings.append(
                {
                    "source": src_raw.strip(),
                    "target": dst_raw.strip(),
                    "kind": infer_rule_kind(src_raw, dst_raw),
                    "provenance": "tier_0_upstream:copenhagen-alliance",
                }
            )
        for rule in added_rules:
            entry: dict[str, Any] = {
                "source": rule["source"].strip(),
                "target": rule["target"].strip(),
                "kind": rule["kind"],
            }
            if "note" in rule:
                entry["note"] = rule["note"]
            if "provenance" in rule:
                entry["provenance"] = rule["provenance"]
            mappings.append(entry)

    out: dict[str, Any] = {
        "schemaVersion": "1.0.0",
        "id": scheme_id,
        "name": name,
        "basedOn": based_on,
        "sources": sources,
        "maxVerses": max_verses,
        "mappings": mappings,
    }
    if upstream.get("partialVerses"):
        # Copenhagen's LXX labels include trailing spaces. Keep the order and
        # leading '-' marker verbatim; whitespace isn't part of a part ID.
        out["partialVerses"] = {
            ref: [part.strip() for part in parts]
            for ref, parts in upstream["partialVerses"].items()
        }
    if excluded_verses:
        out["excludedVerses"] = excluded_verses
    if absent_in_parent:
        out["absentInParent"] = absent_in_parent
    if omitted_parent_verses:
        out["omittedParentVerses"] = omitted_parent_verses
    if unmapped_entries:
        out["unmapped"] = unmapped_entries
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=Path(".cache/copenhagen-alliance"),
    )
    parser.add_argument(
        "--patches-dir",
        type=Path,
        default=Path("data/patches"),
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("data/compiled/schemes"),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify compiled files are up to date instead of writing.",
    )
    args = parser.parse_args(argv)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    stale: list[str] = []

    for scheme_id in SCHEME_META:
        upstream = fetch_upstream(scheme_id, args.cache_dir)
        compiled = compile_scheme(scheme_id, upstream, args.patches_dir)
        rendered = json.dumps(compiled, indent=2, ensure_ascii=False) + "\n"
        out_path = args.out_dir / f"{scheme_id}.json"
        if args.check:
            if not out_path.exists() or out_path.read_text(encoding="utf-8") != rendered:
                stale.append(str(out_path))
        else:
            out_path.write_text(rendered, encoding="utf-8")

    if args.check and stale:
        sys.stderr.write("Stale compiled scheme files:\n" + "\n".join(stale) + "\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
