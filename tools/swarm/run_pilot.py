#!/usr/bin/env python3
"""End-to-end deterministic swarm pilot runner (Track D5).

Connects Linkaverse's copyright-free structural pipeline end-to-end:
  1. Structure extraction from local USFM/USX (--source-dir) or structure JSON (--structure).
  2. Base-scheme sniffing & draft TranslationProfile synthesis (tools/sniff.py).
  3. Deterministic pre-filtering against the chosen base scheme (tools/swarm/prefilter.py).
  4. Optional dual-worker chapter adjudication (tools/swarm/adjudicate.py) across
     <BOOK>_<CH>.worker_a.json and <BOOK>_<CH>.worker_b.json files in --proposals-dir.
  5. Idempotent application of unanimous non-identity consensus alignments into the
     profile's mappingOverrides (tools/swarm/apply_consensus.py), with zero-text checks.

Zero external dependencies (Python 3.9+ stdlib only). Never persists Scripture text.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
FORBIDDEN_KEYS = {"text", "verseText", "content", "scripture", "html"}


def _load_tool(name: str, rel_path: str):
    spec = importlib.util.spec_from_file_location(name, REPO_ROOT / rel_path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _assert_no_text_keys(obj: Any, path: str = "$") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                raise ValueError(f"Forbidden Scripture text key {k!r} at {path}")
            _assert_no_text_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for idx, item in enumerate(obj):
            _assert_no_text_keys(item, f"{path}[{idx}]")


def _adjudication_to_consensus_rules(
    adj: dict[str, Any],
) -> list[dict[str, Any]]:
    """Convert non-identity adjudicated alignments into apply_consensus rule dicts."""
    rules: list[dict[str, Any]] = []
    for row in adj.get("alignments", []):
        src = row["source"]
        targets = row.get("targets", [])
        kind = row["kind"]
        if kind == "exact" and targets == [src]:
            continue
        if kind in {"absent_textual_variant", "absent_canon"} or not targets:
            continue
        if len(targets) == 1:
            target_span = targets[0]
        else:
            # Collapse contiguous same-book multi-verse target list into a range when possible.
            first_book, first_cv = targets[0].split(" ", 1)
            last_book, last_cv = targets[-1].split(" ", 1)
            if first_book == last_book:
                first_ch = first_cv.split(":", 1)[0]
                last_ch, last_v = last_cv.split(":", 1)
                if first_ch == last_ch:
                    target_span = f"{first_book} {first_cv}-{last_v}"
                else:
                    target_span = f"{first_book} {first_cv}-{last_cv}"
            else:
                target_span = targets[0]

        mapped_kind = {
            "renumbered": "renumbered",
            "merged": "merged",
            "split": "split",
            "partial": "partial",
            "exact": "renumbered",
        }.get(kind, "renumbered")
        rules.append(
            {
                "source": src,
                "target": target_span,
                "kind": mapped_kind,
                "note": "Dual-worker adjudicated consensus (tier_1_llm_verified).",
            }
        )
    return rules


def run_pilot(
    *,
    structure: dict[str, Any],
    profile_id: str,
    abbreviation: str,
    language: str,
    name: str | None = None,
    base_scheme_override: str | None = None,
    proposals_dir: Path | None = None,
    schemes_dir: Path | None = None,
    profiles_dir: Path | None = None,
) -> dict[str, Any]:
    _assert_no_text_keys(structure)

    sniff = _load_tool("sniff", "tools/sniff.py")
    prefilter = _load_tool("prefilter", "tools/swarm/prefilter.py")
    adjudicate_mod = _load_tool("adjudicate", "tools/swarm/adjudicate.py")
    apply_mod = _load_tool("apply_consensus", "tools/swarm/apply_consensus.py")

    s_dir = schemes_dir or (REPO_ROOT / "data/compiled/schemes")
    p_dir = profiles_dir or (REPO_ROOT / "registry/profiles")

    analysis = sniff.sniff_structure(structure, schemes_dir=s_dir, profiles_dir=p_dir)
    chosen_base_id = base_scheme_override or analysis["baseScheme"]

    base_scheme_path = s_dir / f"{chosen_base_id}.json"
    if not base_scheme_path.exists():
        raise FileNotFoundError(f"Compiled base scheme not found: {base_scheme_path}")
    base_scheme = json.loads(base_scheme_path.read_text(encoding="utf-8"))

    # If the caller explicitly overrode baseScheme, recompute maxVerseOverrides relative to it.
    if chosen_base_id != analysis["baseScheme"]:
        base_mv = base_scheme.get("maxVerses", {})
        recomputed: dict[str, dict[str, int]] = {}
        for book, chaps in sorted(structure.get("maxVerses", {}).items()):
            b_chaps = base_mv.get(book, [])
            diffs: dict[str, int] = {}
            for idx, mv in enumerate(chaps):
                if idx >= len(b_chaps) or int(b_chaps[idx]) != int(mv):
                    diffs[str(idx + 1)] = int(mv)
            if diffs:
                recomputed[book] = diffs
        analysis = {**analysis, "baseScheme": chosen_base_id, "maxVerseOverrides": recomputed}

    draft = sniff.build_draft_profile(
        sniff=analysis,
        profile_id=profile_id,
        abbreviation=abbreviation,
        name=name or abbreviation,
        language=language,
    )

    prefilter_report = prefilter.prefilter_structure(structure, base_scheme)
    flagged = prefilter_report["flaggedChapters"]

    consensus_chapters: list[str] = []
    disputed_chapters: list[dict[str, Any]] = []
    rejected_chapters: list[dict[str, Any]] = []
    pending_chapters: list[str] = []
    applied_rule_count = 0

    skipped_set = set(structure.get("skippedVerses", []))
    target_max = structure.get("maxVerses", {})

    for item in flagged:
        book = item["book"]
        ch = int(item["chapter"])
        label = f"{book} {ch}"
        if proposals_dir is None:
            pending_chapters.append(label)
            continue

        wa_path = proposals_dir / f"{book}_{ch}.worker_a.json"
        wb_path = proposals_dir / f"{book}_{ch}.worker_b.json"
        if not wa_path.exists() or not wb_path.exists():
            pending_chapters.append(label)
            continue

        wa = json.loads(wa_path.read_text(encoding="utf-8"))
        wb = json.loads(wb_path.read_text(encoding="utf-8"))
        _assert_no_text_keys(wa, str(wa_path))
        _assert_no_text_keys(wb, str(wb_path))

        ch_max = int(target_max[book][ch - 1])
        expected_verses = [
            f"{book} {ch}:{v}"
            for v in range(1, ch_max + 1)
            if f"{book} {ch}:{v}" not in skipped_set
        ]
        adj = adjudicate_mod.adjudicate(wa, wb, expected_verses)
        decision = adj["decision"]

        if decision == "consensus":
            consensus_chapters.append(label)
            rules = _adjudication_to_consensus_rules(adj)
            if rules:
                consensus_payload = {
                    "status": "consensus",
                    "mappings": rules,
                }
                draft, added = apply_mod.apply_consensus_to_profile(draft, consensus_payload)
                applied_rule_count += added
        elif decision == "dispute":
            disputed_chapters.append({"chapter": label, **adj})
        else:
            rejected_chapters.append({"chapter": label, **adj})

    return {
        "profile": draft,
        "report": {
            "profileId": profile_id,
            "fingerprint": analysis["fingerprint"],
            "recommendedBaseScheme": chosen_base_id,
            "hybridHints": analysis.get("hybridHints", []),
            "exactClusterMatches": analysis.get("matchingProfiles", []),
            "prefilter": {
                "totalChapters": prefilter_report["totalChapters"],
                "mechanicalCount": prefilter_report["mechanicalCount"],
                "flaggedCount": prefilter_report["flaggedCount"],
                "flaggedPercent": prefilter_report["flaggedPercent"],
            },
            "adjudication": {
                "consensusChapters": consensus_chapters,
                "disputedChapters": [d["chapter"] for d in disputed_chapters],
                "rejectedChapters": [r["chapter"] for r in rejected_chapters],
                "pendingChapters": pending_chapters,
                "appliedOverrideCount": applied_rule_count,
            },
        },
        "disputes": disputed_chapters,
        "rejected": rejected_chapters,
    }


def main(argv: list[str] | None = None) -> int:
    args_list = sys.argv[1:] if argv is None else argv
    if args_list[:1] == ["chapter"]:
        chapter = _load_tool("chapter_pilot", "tools/swarm/chapter_pilot.py")
        return chapter.run_chapter(
            args_list[1:],
            _load_tool("prefilter", "tools/swarm/prefilter.py"),
            _load_tool("adjudicate", "tools/swarm/adjudicate.py"),
        )

    parser = argparse.ArgumentParser(
        description=__doc__,
        epilog="For two-model verification of a verse-block packet, run: run_pilot.py chapter --help",
    )
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--source-dir", type=Path, help="Local USFM or USX directory to inspect.")
    src_group.add_argument("--structure", type=Path, help="Pre-extracted structure JSON file.")
    parser.add_argument("--id", required=True, dest="profile_id", help="Profile ID to generate.")
    parser.add_argument("--abbreviation", required=True, help="Translation abbreviation.")
    parser.add_argument("--language", required=True, help="BCP-47 language tag.")
    parser.add_argument("--name", default=None, help="Optional display name.")
    parser.add_argument("--base-scheme", default=None, help="Optional explicit base scheme ID.")
    parser.add_argument(
        "--proposals-dir",
        type=Path,
        default=None,
        help="Optional directory with <BOOK>_<CH>.worker_a.json and .worker_b.json proposals.",
    )
    parser.add_argument("--profile-out", type=Path, default=None, help="Path to write resulting profile JSON.")
    parser.add_argument("--report-out", type=Path, default=None, help="Path to write pilot summary JSON.")
    parser.add_argument("--disputes-dir", type=Path, default=None, help="Optional directory for dispute packets.")
    args = parser.parse_args(argv)

    if args.source_dir is not None:
        ext = _load_tool("extract_structure", "tools/extract_structure.py")
        structure = ext.extract_structure(args.source_dir)
    else:
        structure = json.loads(args.structure.read_text(encoding="utf-8"))

    outcome = run_pilot(
        structure=structure,
        profile_id=args.profile_id,
        abbreviation=args.abbreviation,
        language=args.language,
        name=args.name,
        base_scheme_override=args.base_scheme,
        proposals_dir=args.proposals_dir,
    )

    if args.profile_out:
        args.profile_out.parent.mkdir(parents=True, exist_ok=True)
        args.profile_out.write_text(
            json.dumps(outcome["profile"], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    if args.disputes_dir and outcome["disputes"]:
        args.disputes_dir.mkdir(parents=True, exist_ok=True)
        for dispute in outcome["disputes"]:
            slug = dispute["chapter"].replace(" ", "_")
            (args.disputes_dir / f"{slug}.dispute.json").write_text(
                json.dumps(dispute, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )

    rendered_report = json.dumps(outcome["report"], indent=2, ensure_ascii=False) + "\n"
    if args.report_out:
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text(rendered_report, encoding="utf-8")
    else:
        sys.stdout.write(rendered_report)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
