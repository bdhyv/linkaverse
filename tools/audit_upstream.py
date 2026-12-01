#!/usr/bin/env python3
"""Audit upstream Copenhagen Alliance standard versification JSON files.

Checks all seven standard schemes against org.json for:
1. Out-of-bounds source references (relative to the scheme's maxVerses).
2. Out-of-bounds target references (relative to org.json's maxVerses).
3. Uneven range mappings (source span length != target span length).
4. Duplicate/conflicting source references.
5. Many-to-one target collisions.
6. Unaccounted chapter verse-count mismatches (maxVerses differs from org with
   no mapping rule touching that chapter).
7. Dropped org verses inside chapters that have mappings (e.g., PSA 51:1).

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from collections import defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

UPSTREAM_RAW_BASE = (
    "https://raw.githubusercontent.com/nida-institute/versification/master/"
    "versification-mappings/standard-mappings"
)
SCHEMES = ["org", "eng", "lxx", "vul", "rsc", "rso", "ethiopian_custom"]

REF_RE = re.compile(
    r"^(?P<book>[A-Z0-9]{3})\s+"
    r"(?P<ch>\d+):(?P<v1>\d+)(?P<p1>[a-z]+)?"
    r"(?:-(?:(?P<ch2>\d+):)?(?P<v2>\d+)(?P<p2>[a-z]+)?)?$"
)


@dataclass(frozen=True)
class ParsedSpan:
    raw: str
    book: str
    start_ch: int
    start_v: int
    start_part: str | None
    end_ch: int
    end_v: int
    end_part: str | None

    @property
    def is_same_chapter(self) -> bool:
        return self.start_ch == self.end_ch

    @property
    def length(self) -> int | None:
        if not self.is_same_chapter:
            return None
        return self.end_v - self.start_v + 1

    def expand_verses(self) -> list[tuple[str, int, int, str]]:
        if not self.is_same_chapter:
            return []
        if self.start_v == self.end_v:
            return [(self.book, self.start_ch, self.start_v, self.start_part or "")]
        return [
            (self.book, self.start_ch, v, "")
            for v in range(self.start_v, self.end_v + 1)
        ]


def parse_span(raw: str) -> ParsedSpan | None:
    m = REF_RE.match(raw.strip())
    if not m:
        return None
    ch1 = int(m.group("ch"))
    v1 = int(m.group("v1"))
    p1 = m.group("p1")
    ch2 = int(m.group("ch2")) if m.group("ch2") else ch1
    v2 = int(m.group("v2")) if m.group("v2") else v1
    p2 = m.group("p2") if m.group("v2") else p1
    return ParsedSpan(raw.strip(), m.group("book"), ch1, v1, p1, ch2, v2, p2)


def fetch_scheme(name: str, cache_dir: Path | None) -> dict[str, Any]:
    if cache_dir is not None:
        cache_dir.mkdir(parents=True, exist_ok=True)
        cached = cache_dir / f"{name}.json"
        if cached.exists():
            return json.loads(cached.read_text(encoding="utf-8"))
    url = f"{UPSTREAM_RAW_BASE}/{name}.json"
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = resp.read().decode("utf-8")
    if cache_dir is not None:
        (cache_dir / f"{name}.json").write_text(data, encoding="utf-8")
    return json.loads(data)


def max_verse_for(scheme: dict[str, Any], book: str, chapter: int) -> int | None:
    chapters = scheme.get("maxVerses", {}).get(book)
    if not chapters or chapter < 1 or chapter > len(chapters):
        return None
    return int(chapters[chapter - 1])


def verse_in_bounds(scheme: dict[str, Any], book: str, chapter: int, verse: int) -> bool:
    mv = max_verse_for(scheme, book, chapter)
    if mv is None:
        return False
    # Verse 0 represents a superscription/title and is valid when chapter exists.
    return 0 <= verse <= mv


def audit_scheme(
    name: str,
    scheme: dict[str, Any],
    org: dict[str, Any],
) -> dict[str, Any]:
    mapped: dict[str, str] = scheme.get("mappedVerses", {})
    findings: dict[str, list[dict[str, Any]]] = {
        "unparseable": [],
        "source_out_of_bounds": [],
        "target_out_of_bounds": [],
        "uneven_ranges": [],
        "duplicate_sources": [],
        "target_collisions": [],
        "unaccounted_chapter_diffs": [],
        "unmapped_org_verses_in_shifted_chapters": [],
    }

    seen_sources: dict[tuple[str, int, int, str], list[str]] = defaultdict(list)
    seen_targets: dict[tuple[str, int, int, str], list[str]] = defaultdict(list)
    touched_source_chapters: set[tuple[str, int]] = set()
    touched_org_chapters: set[tuple[str, int]] = set()
    mapped_org_verses_by_ch: dict[tuple[str, int], set[int]] = defaultdict(set)

    for src_raw, dst_raw in mapped.items():
        src = parse_span(src_raw)
        dst = parse_span(dst_raw)
        if src is None or dst is None:
            findings["unparseable"].append({"source": src_raw, "target": dst_raw})
            continue

        touched_source_chapters.add((src.book, src.start_ch))
        touched_source_chapters.add((src.book, src.end_ch))
        touched_org_chapters.add((dst.book, dst.start_ch))
        touched_org_chapters.add((dst.book, dst.end_ch))

        src_len = src.length
        dst_len = dst.length
        if src_len is None or dst_len is None or src_len != dst_len:
            findings["uneven_ranges"].append(
                {
                    "source": src_raw,
                    "target": dst_raw,
                    "source_len": src_len,
                    "target_len": dst_len,
                }
            )

        src_verses = src.expand_verses()
        dst_verses = dst.expand_verses()

        # Check bounds on endpoints even if cross-chapter
        src_oob = []
        for b, c, v, _ in src_verses or [(src.book, src.start_ch, src.start_v, None)]:
            if not verse_in_bounds(scheme, b, c, v):
                src_oob.append(f"{b} {c}:{v}")
        if src_oob:
            findings["source_out_of_bounds"].append(
                {
                    "source": src_raw,
                    "target": dst_raw,
                    "max_verse": max_verse_for(scheme, src.book, src.start_ch),
                    "invalid_sample": src_oob[:5],
                    "invalid_count": len(src_oob),
                }
            )

        dst_oob = []
        for b, c, v, _ in dst_verses or [(dst.book, dst.start_ch, dst.start_v, None)]:
            if not verse_in_bounds(org, b, c, v):
                dst_oob.append(f"{b} {c}:{v}")
        if dst_oob:
            findings["target_out_of_bounds"].append(
                {
                    "source": src_raw,
                    "target": dst_raw,
                    "org_max_verse": max_verse_for(org, dst.book, dst.start_ch),
                    "invalid_sample": dst_oob[:5],
                    "invalid_count": len(dst_oob),
                }
            )

        rule_str = f"{src_raw} -> {dst_raw}"
        for sv in src_verses:
            seen_sources[sv].append(rule_str)
        for dv in dst_verses:
            seen_targets[dv].append(rule_str)
            mapped_org_verses_by_ch[(dv[0], dv[1])].add(dv[2])

    for key, rules in sorted(seen_sources.items()):
        if len(rules) > 1:
            b, c, v, p = key
            ref = f"{b} {c}:{v}{p or ''}"
            findings["duplicate_sources"].append({"ref": ref, "rules": rules})

    for key, rules in sorted(seen_targets.items()):
        if len(rules) > 1:
            b, c, v, p = key
            ref = f"{b} {c}:{v}{p or ''}"
            findings["target_collisions"].append({"org_ref": ref, "rules": rules})

    # Check unaccounted chapter maxVerse diffs vs org
    if name != "org":
        org_max = org.get("maxVerses", {})
        sch_max = scheme.get("maxVerses", {})
        for book in sorted(set(sch_max.keys()) & set(org_max.keys())):
            s_chaps = sch_max[book]
            o_chaps = org_max[book]
            for idx in range(max(len(s_chaps), len(o_chaps))):
                ch = idx + 1
                sv = int(s_chaps[idx]) if idx < len(s_chaps) else None
                ov = int(o_chaps[idx]) if idx < len(o_chaps) else None
                if sv != ov and (book, ch) not in touched_source_chapters and (book, ch) not in touched_org_chapters:
                    findings["unaccounted_chapter_diffs"].append(
                        {
                            "book": book,
                            "chapter": ch,
                            "scheme_max": sv,
                            "org_max": ov,
                        }
                    )

        # Detect dropped org verses inside chapters where the scheme maps the chapter
        for book, ch in sorted(touched_org_chapters):
            org_mv = max_verse_for(org, book, ch)
            if org_mv is None:
                continue
            mapped_vs = mapped_org_verses_by_ch[(book, ch)]
            # Only flag chapters where nearly the whole chapter was remapped (e.g., Psalm shifts)
            # and a specific interior/leading verse was skipped.
            if len(mapped_vs) >= 3:
                min_v, max_v = min(mapped_vs), max(mapped_vs)
                # Check verse 1 if mapping starts at verse 2 (like PSA 51:0 -> 51:2)
                missing = []
                if min_v == 2 and (book, ch) in touched_source_chapters:
                    missing.append(1)
                for v in range(max(1, min_v), max_v + 1):
                    if v not in mapped_vs:
                        missing.append(v)
                if missing:
                    findings["unmapped_org_verses_in_shifted_chapters"].append(
                        {
                            "book": book,
                            "chapter": ch,
                            "org_max": org_mv,
                            "missing_org_verses": missing[:10],
                            "missing_count": len(missing),
                        }
                    )

    return {
        "scheme": name,
        "books": len(scheme.get("maxVerses", {})),
        "mapping_rules": len(mapped),
        "partial_verses": len(scheme.get("partialVerses", {})),
        "excluded_verses": len(scheme.get("excludedVerses", [])),
        "counts": {k: len(v) for k, v in findings.items()},
        "findings": findings,
    }


def render_markdown(results: list[dict[str, Any]]) -> str:
    lines: list[str] = []
    lines.append("# Copenhagen Alliance standard versification audit")
    lines.append("")
    lines.append(
        f"Generated on {date.today().isoformat()} by `tools/audit_upstream.py` against "
        "`nida-institute/versification` (`versification-mappings/standard-mappings/*.json`)."
    )
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(
        "| Scheme | Books | Rules | Partial | Source OOB | Target OOB | Uneven ranges | Dup sources | Target collisions | Unaccounted ch diffs | Dropped org verses |"
    )
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|")
    for r in results:
        c = r["counts"]
        lines.append(
            f"| `{r['scheme']}` | {r['books']} | {r['mapping_rules']} | {r['partial_verses']} | "
            f"{c['source_out_of_bounds']} | {c['target_out_of_bounds']} | {c['uneven_ranges']} | "
            f"{c['duplicate_sources']} | {c['target_collisions']} | {c['unaccounted_chapter_diffs']} | "
            f"{c['unmapped_org_verses_in_shifted_chapters']} |"
        )
    lines.append("")

    for r in results:
        if r["scheme"] == "org" and sum(r["counts"].values()) == 0:
            continue
        lines.append(f"## `{r['scheme']}`")
        lines.append("")
        f = r["findings"]

        if f["uneven_ranges"]:
            lines.append(f"### Uneven ranges ({len(f['uneven_ranges'])})")
            lines.append("")
            for item in f["uneven_ranges"]:
                lines.append(
                    f"- `{item['source']}` -> `{item['target']}` "
                    f"(source len={item['source_len']}, target len={item['target_len']})"
                )
            lines.append("")

        if f["source_out_of_bounds"]:
            lines.append(f"### Source out of bounds ({len(f['source_out_of_bounds'])})")
            lines.append("")
            for item in f["source_out_of_bounds"][:25]:
                sample = ", ".join(item["invalid_sample"])
                lines.append(
                    f"- `{item['source']}` -> `{item['target']}` "
                    f"(scheme max={item['max_verse']}; {item['invalid_count']} invalid, e.g. `{sample}`)"
                )
            if len(f["source_out_of_bounds"]) > 25:
                lines.append(f"- ... and {len(f['source_out_of_bounds']) - 25} more.")
            lines.append("")

        if f["target_out_of_bounds"]:
            lines.append(f"### Target out of bounds ({len(f['target_out_of_bounds'])})")
            lines.append("")
            for item in f["target_out_of_bounds"][:25]:
                sample = ", ".join(item["invalid_sample"])
                lines.append(
                    f"- `{item['source']}` -> `{item['target']}` "
                    f"(org max={item['org_max_verse']}; {item['invalid_count']} invalid, e.g. `{sample}`)"
                )
            if len(f["target_out_of_bounds"]) > 25:
                lines.append(f"- ... and {len(f['target_out_of_bounds']) - 25} more.")
            lines.append("")

        if f["duplicate_sources"]:
            lines.append(f"### Duplicate source references ({len(f['duplicate_sources'])})")
            lines.append("")
            for item in f["duplicate_sources"][:20]:
                joined = "; ".join(f"`{x}`" for x in item["rules"])
                lines.append(f"- `{item['ref']}`: {joined}")
            if len(f["duplicate_sources"]) > 20:
                lines.append(f"- ... and {len(f['duplicate_sources']) - 20} more.")
            lines.append("")

        if f["unaccounted_chapter_diffs"]:
            lines.append(
                f"### Unaccounted chapter verse-count diffs vs `org` ({len(f['unaccounted_chapter_diffs'])})"
            )
            lines.append("")
            for item in f["unaccounted_chapter_diffs"][:30]:
                lines.append(
                    f"- `{item['book']} {item['chapter']}`: "
                    f"`{r['scheme']}` max={item['scheme_max']}, `org` max={item['org_max']}"
                )
            if len(f["unaccounted_chapter_diffs"]) > 30:
                lines.append(f"- ... and {len(f['unaccounted_chapter_diffs']) - 30} more.")
            lines.append("")

        if f["unmapped_org_verses_in_shifted_chapters"]:
            lines.append(
                f"### Dropped `org` verses in shifted chapters ({len(f['unmapped_org_verses_in_shifted_chapters'])})"
            )
            lines.append("")
            for item in f["unmapped_org_verses_in_shifted_chapters"][:25]:
                missing = ", ".join(str(v) for v in item["missing_org_verses"])
                lines.append(
                    f"- `{item['book']} {item['chapter']}` (org max={item['org_max']}): "
                    f"skipped org verse(s) `{missing}`"
                )
            if len(f["unmapped_org_verses_in_shifted_chapters"]) > 25:
                lines.append(
                    f"- ... and {len(f['unmapped_org_verses_in_shifted_chapters']) - 25} more."
                )
            lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=Path(".cache/copenhagen-alliance"),
        help="Directory to cache downloaded upstream JSON files.",
    )
    parser.add_argument(
        "--markdown-out",
        type=Path,
        default=None,
        help="Write a Markdown audit report to this path.",
    )
    parser.add_argument(
        "--json-out",
        type=Path,
        default=None,
        help="Write the full JSON audit report to this path.",
    )
    args = parser.parse_args(argv)

    loaded = {name: fetch_scheme(name, args.cache_dir) for name in SCHEMES}
    org = loaded["org"]
    results = [audit_scheme(name, loaded[name], org) for name in SCHEMES]

    md = render_markdown(results)
    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(md, encoding="utf-8")
    else:
        sys.stdout.write(md)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
