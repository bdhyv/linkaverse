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
from pathlib import Path
from typing import Any

if __package__:
    from .copenhagen import REVISION, SOURCE, fetch_scheme
    from .schema_checks import Schema, read_json
else:
    from copenhagen import REVISION, SOURCE, fetch_scheme
    from schema_checks import Schema, read_json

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


SCHEMAS = Path(__file__).resolve().parents[1] / "spec/schemas"
SCHEME = Schema(read_json(SCHEMAS / "versification-scheme.schema.json"))
PATCH = Schema(read_json(SCHEMAS / "scheme-patch.schema.json"), [SCHEME])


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
            "url": f"{SOURCE}/{scheme_id}.json",
            "commit": REVISION,
            "license": "CC-BY-SA-4.0",
        }
    ]

    # Normalize maxVerses to integers
    max_verses: dict[str, list[int]] = {}
    for book, counts in upstream.get("maxVerses", {}).items():
        max_verses[book] = [int(c) for c in counts]

    # Collect patches sequentially so later patches can supersede earlier patch rules
    originals = dict(upstream.get("mappedVerses", {}))
    added_rules: dict[str, dict[str, Any]] = {}
    excluded_verses: list[str] = list(upstream.get("excludedVerses", []))
    absent_in_parent: list[str] = []
    omitted_parent_verses: list[str] = []
    unmapped_entries: list[dict[str, Any]] = []
    seen_unmapped: set[tuple[str, str]] = set()
    scheme_patch_dir = patches_dir / scheme_id
    if scheme_patch_dir.exists():
        for patch_file in sorted(scheme_patch_dir.glob("*.json")):
            patch = read_json(patch_file)
            error = next(PATCH.errors(patch), None)
            if error:
                raise ValueError(f"{patch_file}: {error}")
            if patch.get("scheme") != scheme_id:
                raise ValueError(f"Patch {patch_file} scheme mismatch: {patch.get('scheme')}")
            patch_removed_books = set(patch.get("removeBooks", []))
            for book in patch.get("removeBooks", []):
                if book not in max_verses:
                    raise ValueError(f"{patch_file}: removeBooks references absent book {book}")
                max_verses.pop(book)
            if patch_removed_books:
                for rules in (originals, added_rules):
                    for ref in list(rules):
                        if ref.split()[0] in patch_removed_books:
                            del rules[ref]
            for book, counts in patch.get("replaceMaxVerses", {}).items():
                if book not in max_verses or not isinstance(counts, list) or not counts:
                    raise ValueError(f"{patch_file}: expected chapter maxima for an existing book")
                if any(type(n) is not int or n < 1 for n in counts):
                    raise ValueError(f"{patch_file}: invalid chapter maximum for {book}")
                max_verses[book] = counts
            for ref in patch["remove"]:
                if ref in originals:
                    del originals[ref]
                elif ref in added_rules:
                    del added_rules[ref]
                else:
                    raise ValueError(f"{patch_file}: remove references no active rule at {ref}")
            for rule in patch["add"]:
                ref = rule["source"]
                if ref in originals or ref in added_rules:
                    raise ValueError(f"{patch_file}: explicitly remove the existing rule at {ref} first")
                added_rules[ref] = rule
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
                if key in seen_unmapped:
                    raise ValueError(f"{patch_file}: duplicate unmapped entry at {ref} ({side})")
                seen_unmapped.add(key)
                entry_u: dict[str, Any] = {"ref": ref, "reason": item["reason"]}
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
        if originals or added_rules:
            raise ValueError(f"{scheme_id}: root has no parent; review outgoing mappings in a root patch")
    else:
        for src_raw, dst_raw in originals.items():
            mappings.append(
                {
                    "source": src_raw.strip(),
                    "target": dst_raw.strip(),
                    "kind": infer_rule_kind(src_raw, dst_raw),
                    "provenance": "tier_0_upstream:copenhagen-alliance",
                }
            )
        for rule in added_rules.values():
            entry = {k: rule[k] for k in ("source", "target", "kind")}
            if "note" in rule:
                entry["note"] = rule["note"]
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
    error = next(SCHEME.errors(out), None)
    if error:
        raise ValueError(f"{scheme_id}: invalid compiled scheme: {error}")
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
    parser.add_argument("--offline", action="store_true", help="Use only verified, previously cached inputs.")
    args = parser.parse_args(argv)

    # Preflight every input and patch before publishing any scheme.
    rendered = {}
    try:
        if not args.patches_dir.is_dir():
            raise ValueError(f"missing patches directory: {args.patches_dir}")
        for path in sorted(args.patches_dir.rglob("*.json")):
            if path.parent.parent != args.patches_dir or path.parent.name not in SCHEME_META:
                raise ValueError(f"unrecognized patch path: {path}")
        for scheme_id in SCHEME_META:
            upstream = fetch_scheme(scheme_id, args.cache_dir, offline=args.offline)
            compiled = compile_scheme(scheme_id, upstream, args.patches_dir)
            rendered[args.out_dir / f"{scheme_id}.json"] = (
                json.dumps(compiled, indent=2, ensure_ascii=False) + "\n"
            ).encode("utf-8")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    if args.check:
        stale = [p for p, raw in rendered.items() if not p.is_file() or p.read_bytes() != raw]
        stale.extend(sorted(set(args.out_dir.glob("*.json")) - rendered.keys()))
        if stale:
            sys.stderr.write("Stale compiled scheme files:\n" + "\n".join(map(str, stale)) + "\n")
            return 1
    else:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for path, raw in rendered.items():
            path.write_bytes(raw)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
