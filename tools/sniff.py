#!/usr/bin/env python3
"""Score a Bible structural JSON against compiled schemes and output a draft TranslationProfile.

Pairs directly with tools/extract_structure.py:

    python3 tools/extract_structure.py /path/to/edition | \\
      python3 tools/sniff.py --report

Accepts structural JSON (maxVerses, optional skippedVerses, optional bridges) via
--structure <file> or stdin. Zero Scripture text is accepted or emitted.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "tools"))
from extract_structure import validate_structure
from profile_counts import chapter_overrides, compute_fingerprint
from schema_checks import Schema, parse_json, read_json
from swarm.prefilter import prefilter_structure

SCHEMES_DIR = REPO_ROOT / "data/compiled/schemes"
PROFILES_DIR = REPO_ROOT / "registry/profiles"

DRAFT_SCHEMA = Schema(read_json(REPO_ROOT / "spec/schemas/translation-profile.schema.json"))

PROTESTANT_66 = frozenset({
    "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT", "1SA", "2SA",
    "1KI", "2KI", "1CH", "2CH", "EZR", "NEH", "EST", "JOB", "PSA", "PRO",
    "ECC", "SNG", "ISA", "JER", "LAM", "EZK", "DAN", "HOS", "JOL", "AMO",
    "OBA", "JON", "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL",
    "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
    "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
    "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
})
NT_27 = frozenset({
    "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
    "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
    "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
})
OT_NON_PSA = PROTESTANT_66 - NT_27 - {"PSA"}


def infer_canon(books: list[str]) -> dict[str, Any]:
    bset = set(books)
    if bset == PROTESTANT_66:
        return {"type": "protestant_66"}
    if bset == NT_27:
        return {"type": "nt_only"}
    return {"type": "custom", "books": sorted(books)}


def _score_book_subset(
    max_verses: dict[str, list[int]],
    scheme_mv: dict[str, list[int]],
    books: set[str],
) -> tuple[int, int]:
    exact = 0
    compared = 0
    for book in books:
        if book not in max_verses or book not in scheme_mv:
            continue
        obs = max_verses[book]
        sch = scheme_mv[book]
        for idx, mv in enumerate(obs):
            compared += 1
            if idx < len(sch) and sch[idx] == mv:
                exact += 1
    return exact, compared


def sniff_structure(
    structure: dict[str, Any],
    schemes_dir: Path = SCHEMES_DIR,
    profiles_dir: Path = PROFILES_DIR,
    base_scheme: str | None = None,
) -> dict[str, Any]:
    validate_structure(structure)
    max_verses = structure["maxVerses"]

    schemes: dict[str, dict[str, Any]] = {}
    for path in sorted(schemes_dir.glob("*.json")):
        raw = read_json(path)
        if raw["id"] != path.stem:
            raise ValueError(f"Scheme ID does not match {path.name}")
        schemes[raw["id"]] = raw
    if not schemes:
        raise ValueError("No compiled schemes available")
    if base_scheme is not None and base_scheme not in schemes:
        raise ValueError("Unknown base scheme")

    candidates: list[dict[str, Any]] = []
    for sid, sch in schemes.items():
        sch_mv = sch["maxVerses"]
        mismatches = 0
        compared = 0
        book_missing = 0
        for book, chaps in max_verses.items():
            if book not in sch_mv:
                book_missing += 1
                mismatches += len(chaps)
                compared += len(chaps)
                continue
            sch_chaps = sch_mv[book]
            for idx, mv in enumerate(chaps):
                compared += 1
                if idx >= len(sch_chaps) or sch_chaps[idx] != mv:
                    mismatches += 1
        match_rate = round((compared - mismatches) / compared, 4) if compared else 0.0
        candidates.append(
            {
                "scheme": sid,
                "mismatches": mismatches,
                "comparedChapters": compared,
                "missingBooks": book_missing,
                "matchRate": match_rate,
            }
        )

    candidates.sort(key=lambda c: (c["mismatches"], c["missingBooks"], c["scheme"]))
    best = candidates[0]
    tied = [c["scheme"] for c in candidates
            if (c["mismatches"], c["missingBooks"]) == (best["mismatches"], best["missingBooks"])]
    selected = base_scheme or best["scheme"]
    selected_scheme = schemes[selected]
    overrides = chapter_overrides(max_verses, selected_scheme["maxVerses"])

    # Detect hybrid hints (e.g. org Psalms + eng OT boundaries)
    hybrid_hints: list[str] = []
    if "PSA" in max_verses and "org" in schemes and "eng" in schemes:
        psa_org = _score_book_subset(max_verses, schemes["org"]["maxVerses"], {"PSA"})
        psa_eng = _score_book_subset(max_verses, schemes["eng"]["maxVerses"], {"PSA"})
        ot_org = _score_book_subset(max_verses, schemes["org"]["maxVerses"], set(OT_NON_PSA))
        ot_eng = _score_book_subset(max_verses, schemes["eng"]["maxVerses"], set(OT_NON_PSA))
        if psa_org[0] > psa_eng[0] + 10 and ot_eng[0] > ot_org[0] + 5:
            hybrid_hints.append("org_psalms_with_eng_ot_boundaries")
        elif psa_eng[0] > psa_org[0] + 10 and ot_org[0] > ot_eng[0] + 5:
            hybrid_hints.append("eng_psalms_with_org_ot_boundaries")

    fp = compute_fingerprint(max_verses)
    matching_profiles: list[str] = []
    if profiles_dir.is_dir():
        for p in sorted(profiles_dir.glob("*.json")):
            try:
                pdata = json.loads(p.read_text(encoding="utf-8"))
            except ValueError:
                continue
            if pdata.get("fingerprint") == fp:
                matching_profiles.append(pdata["id"])

    confidence_score = next(c["matchRate"] for c in candidates if c["scheme"] == selected)
    if len(tied) > 1 or selected not in tied:
        confidence_label = "low"
    elif confidence_score >= 0.985 and not hybrid_hints:
        confidence_label = "high"
    elif confidence_score >= 0.90:
        confidence_label = "medium"
    else:
        confidence_label = "low"

    return {
        "baseScheme": selected,
        "bestSchemes": tied,
        "requiresBaseChoice": base_scheme is None and len(tied) > 1,
        "confidence": confidence_label,
        "confidenceScore": confidence_score,
        "fingerprint": fp,
        "canon": infer_canon(list(max_verses.keys())),
        "maxVerseOverrides": overrides,
        "skippedVerses": list(structure.get("skippedVerses", [])),
        "bridges": list(structure.get("bridges", [])),
        "prefilter": prefilter_structure(structure, selected_scheme),
        "hybridHints": hybrid_hints,
        "matchingProfiles": matching_profiles,
        "candidates": candidates[:5],
    }


def build_draft_profile(
    sniff: dict[str, Any],
    profile_id: str,
    abbreviation: str,
    name: str,
    language: str,
) -> dict[str, Any]:
    if sniff["requiresBaseChoice"]:
        raise ValueError("Tied base schemes; review --report and choose --base-scheme: "
                         + ", ".join(sniff["bestSchemes"]))
    if any(re.search("[a-z]", ref) for ref in sniff["bridges"]):
        raise ValueError("Subverse bridges need manual review; use --report to preserve their exact labels")
    guards = []
    for item in sniff["prefilter"]["flaggedChapters"]:
        if not item["targetMax"] and not item["baseMax"]:
            continue
        side = "both"
        if not item["targetMax"]:
            side = "parent"
        elif not item["baseMax"]:
            side = "source"
        guards.append({
            "ref": f"{item['book']} {item['chapter']}", "side": side,
            "reason": "unverified_structural_delta",
            "note": "Awaiting review of structural differences or a known divergence zone.",
        })
    draft = {
        "schemaVersion": "1.0.0",
        "id": profile_id,
        "abbreviation": abbreviation,
        "name": name,
        "language": language,
        "baseScheme": sniff["baseScheme"],
        "canon": sniff["canon"],
        "maxVerseOverrides": sniff["maxVerseOverrides"],
        "omissions": [],
        "unmapped": guards,
        "bridges": sniff["bridges"],
        "mappingOverrides": [],
        "fingerprint": sniff["fingerprint"],
    }
    error = next(DRAFT_SCHEMA.errors(draft), None)
    if error:
        raise ValueError(f"Invalid draft: {error}")
    return draft


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--structure",
        type=Path,
        default=None,
        help="Path to structure JSON (default: read from stdin)",
    )
    parser.add_argument("--id", dest="profile_id", default="draft-profile")
    parser.add_argument("--abbr", default="DRAFT")
    parser.add_argument("--name", default="Draft Translation Profile")
    parser.add_argument("--lang", default="und")
    parser.add_argument("--base-scheme", help="Select a compiled scheme explicitly (required for tied drafts)")
    parser.add_argument(
        "--report",
        action="store_true",
        help="Emit full diagnostic sniff report instead of a draft TranslationProfile JSON",
    )
    args = parser.parse_args(argv)

    try:
        raw_text = (
            args.structure.read_text(encoding="utf-8")
            if args.structure is not None
            else sys.stdin.read()
        )
        sniff = sniff_structure(parse_json(raw_text), base_scheme=args.base_scheme)
        result = sniff if args.report else build_draft_profile(
            sniff, args.profile_id, args.abbr, args.name, args.lang)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")

    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
