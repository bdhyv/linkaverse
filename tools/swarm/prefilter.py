#!/usr/bin/env python3
"""Deterministic pre-filter for Linkaverse swarm verification.

Given a Bible's structural summary (chapter maxVerses, optional skipped verses
and bridges) and a base scheme, classifies every chapter as either:
- tier_0_mechanical (clean structural match outside known divergence zones), or
- flagged (needs text-grounded dual-agent alignment on open-licensed text).

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

# Chapters known to diverge across traditions even when verse counts match.
KNOWN_DIVERGENCE_ZONES: dict[str, set[int]] = {
    "GEN": {31, 32},
    "EXO": {7, 8, 20, 21, 22, 36, 37, 38, 39},
    "LEV": {5, 6},
    "NUM": {16, 17, 25, 26, 29, 30},
    "DEU": {5, 12, 13, 22, 23, 28, 29},
    "1SA": {20, 21, 23, 24},
    "1KI": {4, 5, 22},
    "2KI": {11, 12},
    "1CH": {5, 6, 12},
    "2CH": {1, 2, 13, 14},
    "NEH": {3, 4, 7, 9, 10},
    "JOB": {40, 41},
    "PSA": set(range(3, 149)),
    "ECC": {4, 5},
    "SNG": {1, 6, 7},
    "ISA": {8, 9, 63, 64},
    "JER": {8, 9, *range(25, 52)},
    "EZK": {20, 21},
    "DAN": {3, 4, 5, 6},
    "HOS": {1, 2, 11, 12, 13, 14},
    "JOL": {2, 3, 4},
    "JON": {1, 2},
    "MIC": {4, 5},
    "NAM": {1, 2},
    "ZEC": {1, 2},
    "MAL": {3, 4},
    "MAT": {17, 18, 23},
    "MRK": {7, 9, 11, 15, 16},
    "LUK": {17, 23},
    "JHN": {5, 7, 8},
    "ACT": {8, 15, 19, 24, 28},
    "ROM": {14, 16},
    "2CO": {13},
    "1JN": {5},
    "3JN": {1},
    "REV": {12, 13},
}


def prefilter_structure(
    target_structure: dict[str, Any],
    base_scheme: dict[str, Any],
) -> dict[str, Any]:
    target_max: dict[str, list[int]] = target_structure.get("maxVerses", {})
    base_max: dict[str, list[int]] = base_scheme.get("maxVerses", {})

    skipped_by_ch: set[tuple[str, int]] = set()
    for ref in target_structure.get("skippedVerses", []):
        parts = ref.split()
        if len(parts) == 2 and ":" in parts[1]:
            skipped_by_ch.add((parts[0], int(parts[1].split(":")[0])))

    bridged_by_ch: set[tuple[str, int]] = set()
    for ref in target_structure.get("bridges", []):
        parts = ref.split()
        if len(parts) == 2 and ":" in parts[1]:
            bridged_by_ch.add((parts[0], int(parts[1].split(":")[0])))

    mechanical: list[str] = []
    flagged: list[dict[str, Any]] = []

    for book in sorted(target_max.keys()):
        t_chaps = target_max[book]
        b_chaps = base_max.get(book, [])
        for idx, t_mv in enumerate(t_chaps):
            ch = idx + 1
            b_mv = b_chaps[idx] if idx < len(b_chaps) else None
            reasons: list[str] = []
            if b_mv is None:
                reasons.append("chapter_absent_in_base")
            elif int(t_mv) != int(b_mv):
                reasons.append(f"verse_count_diff(target={t_mv},base={b_mv})")
            if ch in KNOWN_DIVERGENCE_ZONES.get(book, set()):
                reasons.append("known_divergence_zone")
            if (book, ch) in skipped_by_ch:
                reasons.append("skipped_verse")
            if (book, ch) in bridged_by_ch:
                reasons.append("bridged_verse")

            if reasons:
                flagged.append(
                    {
                        "book": book,
                        "chapter": ch,
                        "targetMax": int(t_mv),
                        "baseMax": int(b_mv) if b_mv is not None else None,
                        "reasons": reasons,
                    }
                )
            else:
                mechanical.append(f"{book} {ch}")

    total = len(mechanical) + len(flagged)
    return {
        "baseScheme": base_scheme.get("id"),
        "totalChapters": total,
        "mechanicalCount": len(mechanical),
        "flaggedCount": len(flagged),
        "flaggedPercent": round((len(flagged) / total * 100.0), 2) if total else 0.0,
        "flaggedChapters": flagged,
    }


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from extract_structure import validate_structure
    from schema_checks import read_json

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--structure", type=Path, required=True, help="Target structure JSON path.")
    parser.add_argument(
        "--base-scheme",
        type=Path,
        default=Path("data/compiled/schemes/org.json"),
        help="Compiled base scheme JSON path.",
    )
    parser.add_argument("--out", type=Path, default=None, help="Output JSON path.")
    args = parser.parse_args(argv)

    try:
        target = read_json(args.structure)
        validate_structure(target)
        base = read_json(args.base_scheme)
        report = prefilter_structure(target, base)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
