#!/usr/bin/env python3
"""Apply adjudicated swarm consensus rules into a TranslationProfile's mappingOverrides.

The CLI consumes prepared {status, mappings} artifacts. The pilot converts
adjudicated rows with the chosen anchor table before applying them.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packages/python"))
sys.path.insert(0, str(REPO_ROOT / "tools/yvp"))

from bridge_bounds import reconstruct_profile_max_verses, scheme_maxima
from linkaverse.model import VerseSpan
from linkaverse.ref import expand_span_points, parse_point, parse_span

FORBIDDEN_KEYS = {"text", "verseText", "content", "scripture", "html"}
ALLOWED_KINDS = {
    "parallel_range",
    "renumber",
    "split",
    "merge",
    "partial",
    "cross_book",
}
ALIASES = {"renumbered": "renumber", "merged": "merge"}


def _assert_no_text_keys(obj: Any, path: str = "$") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                raise ValueError(f"Forbidden text key {k!r} at {path}")
            _assert_no_text_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _assert_no_text_keys(item, f"{path}[{i}]")


def _checked_span(ref: str, maxima: dict[str, list[int]]) -> VerseSpan:
    span = parse_span(ref)
    counts = maxima.get(span.book, [])
    if (span.start_chapter < 1 or span.end_chapter > len(counts)
            or not all(counts[span.start_chapter - 1:span.end_chapter])
            or span.start_verse > counts[span.start_chapter - 1]
            or span.end_verse > counts[span.end_chapter - 1]):
        raise ValueError(f"Outside chapter bounds: {span.format()}")
    return span


def _ordered_span(refs: list[str], maxima: dict[str, list[int]]) -> str:
    """A single profile span must expand back to exactly the worker's list."""
    points = [parse_point(ref) for ref in refs]
    first, last = points[0], points[-1]
    if first.book != last.book:
        raise ValueError("One span cannot cover multiple books")
    span = VerseSpan(first.book, first.chapter, first.verse, last.chapter, last.verse,
                     first.part, last.part)
    checked = _checked_span(span.format(), maxima)
    if expand_span_points(checked, maxima) != points:
        raise ValueError("Coordinates do not form one lossless ordered span")
    return checked.format()


def chapter_rules(adj: dict, source: dict[str, list[int]], anchor: dict[str, list[int]]) -> tuple[list, list]:
    """Translate a fully adjudicated chapter or reject it as a unit."""
    if adj.get("decision") != "consensus" or not adj.get("alignments"):
        raise ValueError("Expected adjudicated chapter consensus")
    rules, abstentions = [], []
    merges: dict[str, list[str]] = {}
    for row in adj["alignments"]:
        src, targets, kind = row["source"], row["targets"], row["kind"]
        if kind == "unmapped":
            abstentions.append({"ref": src, "side": "source", "reason": "unverified_structural_delta",
                                "note": "Dual-worker abstention; no verified correspondence."})
            continue
        if not targets:
            raise ValueError(f"{kind} needs independent omission or canon evidence")
        if kind == "merged" and len(targets) == 1:
            merges.setdefault(targets[0], []).append(src)
            continue
        if (kind == "split" and len(targets) < 2) or (kind == "renumbered" and len(targets) != 1):
            raise ValueError(f"Inconsistent target count for {kind}")
        dst = _ordered_span(targets, anchor)
        # Include identities in overlap checks before dropping them from the profile.
        if kind == "exact":
            kind = "renumber"
        elif src[:3] != dst[:3]:
            kind = "cross_book"
        rules.append({"source": src, "target": dst, "kind": kind})
    for dst, sources in merges.items():
        if len(sources) < 2:
            raise ValueError("Incomplete many-to-one merge")
        rules.append({"source": _ordered_span(sources, source), "target": _ordered_span([dst], anchor),
                      "kind": "merge"})
    for rule in rules:
        rule["note"] = "Dual-worker adjudicated consensus (tier_1_llm_verified)."
    return rules, abstentions


def _overlap(a: VerseSpan, b: VerseSpan) -> bool:
    if a.book != b.book:
        return False
    if a.is_single_verse and b.is_single_verse and a.start_part and b.start_part:
        return a == b
    return ((a.start_chapter, a.start_verse) <= (b.end_chapter, b.end_verse)
            and (b.start_chapter, b.start_verse) <= (a.end_chapter, a.end_verse))


def apply_consensus_to_profile(
    profile: dict[str, Any],
    consensus: dict[str, Any],
    *,
    base_maxima: dict[str, list[int]] | None = None,
) -> tuple[dict[str, Any], int]:
    """Merge verified consensus mapping rules into a TranslationProfile dict.

    Returns (updated_profile, added_count). Never replace prior evidence.
    """
    _assert_no_text_keys(consensus)
    if (not isinstance(consensus, dict) or consensus.get("status") != "consensus"
            or not isinstance(consensus.get("mappings"), list)
            or any(k in consensus for k in ("decision", "alignments", "unmapped"))):
        raise ValueError("Expected a prepared consensus mapping list, not raw worker decisions")

    if base_maxima is None and profile.get("baseScheme"):
        base_maxima = scheme_maxima(profile["baseScheme"])
    if base_maxima is not None:
        source_maxima = reconstruct_profile_max_verses(profile, base_maxima)

    existing = list(profile.get("mappingOverrides", []))
    claimed = [(parse_span(r["source"]), parse_span(r["target"]), ALIASES.get(r["kind"], r["kind"]))
               for r in existing]

    changed = 0
    for rule in consensus["mappings"]:
        if not isinstance(rule, dict) or not all(isinstance(rule.get(k), str) for k in ("source", "target", "kind")):
            raise ValueError("Expected a mapping with source, target and kind")
        kind = ALIASES.get(rule["kind"], rule["kind"])
        if kind not in ALLOWED_KINDS:
            raise ValueError(f"Unsupported mapping kind: {kind!r}")
        if base_maxima is None:
            src, dst = parse_span(rule["source"]), parse_span(rule["target"])
        else:
            src = _checked_span(rule["source"], source_maxima)
            dst = _checked_span(rule["target"], base_maxima)
            left = expand_span_points(src, source_maxima)
            right = expand_span_points(dst, base_maxima)
            if (not left or not right or left[-1] != src.end_point or right[-1] != dst.end_point
                    or (len(left) != len(right) and min(len(left), len(right)) != 1)):
                raise ValueError("Resolver cannot index this mapping without losing coordinates")
            if kind in ("parallel_range", "renumber") and len(left) != len(right):
                raise ValueError("Unequal spans require an explicit non-bijective relation")
        if (src, dst, kind) in claimed:
            continue
        if any(_overlap(src, s) or _overlap(dst, d) for s, d, _ in claimed):
            raise ValueError(f"Conflicting mapping at {src.format()} -> {dst.format()}")
        claimed.append((src, dst, kind))
        if src == dst and kind in ("renumber", "parallel_range"):
            continue
        entry: dict[str, Any] = {
            "source": src.format(),
            "target": dst.format(),
            "kind": kind,
        }
        if rule.get("note"):
            entry["note"] = str(rule["note"])
        existing.append(entry)
        changed += 1

    updated = dict(profile)
    updated["mappingOverrides"] = existing
    return updated, changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True, help="Target registry/profiles/<id>.json")
    parser.add_argument("--consensus", type=Path, required=True, help="Prepared {status, mappings} JSON file")
    parser.add_argument("--dry-run", action="store_true", help="Validate and report changes without writing")
    args = parser.parse_args(argv)

    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    consensus = json.loads(args.consensus.read_text(encoding="utf-8"))
    if not profile.get("baseScheme"):
        parser.error("Profile must declare a baseScheme to check chapter bounds")
    try:
        updated, changed = apply_consensus_to_profile(profile, consensus)
    except ValueError as exc:
        parser.error(str(exc))

    if not args.dry_run and changed > 0:
        args.profile.write_text(
            json.dumps(updated, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    print(
        f"Profile {profile.get('id')}: applied {changed} mapping override(s) "
        f"(total={len(updated['mappingOverrides'])}, dry_run={args.dry_run})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
