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
sys.path.insert(0, str(REPO_ROOT / "tools"))
from schema_checks import read_json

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
    adjudicate_mod = _load_tool("adjudicate", "tools/swarm/adjudicate.py")
    apply_mod = _load_tool("apply_consensus", "tools/swarm/apply_consensus.py")

    s_dir = schemes_dir or (REPO_ROOT / "data/compiled/schemes")
    p_dir = profiles_dir or (REPO_ROOT / "registry/profiles")

    analysis = sniff.sniff_structure(structure, schemes_dir=s_dir, profiles_dir=p_dir,
                                     base_scheme=base_scheme_override)
    chosen_base_id = analysis["baseScheme"]
    base_scheme = read_json(s_dir / f"{chosen_base_id}.json")

    draft = sniff.build_draft_profile(
        sniff=analysis,
        profile_id=profile_id,
        abbreviation=abbreviation,
        name=name or abbreviation,
        language=language,
    )

    prefilter_report = analysis["prefilter"]
    flagged = prefilter_report["flaggedChapters"]

    consensus_chapters: list[str] = []
    disputed_chapters: list[dict[str, Any]] = []
    rejected_chapters: list[dict[str, Any]] = []
    pending_chapters: list[str] = []
    applied_rule_count = 0
    abstention_count = 0
    base_max = base_scheme["maxVerses"]
    anchors = None
    claimed_anchors: dict[str, set[str]] = {}

    skipped_set = set(structure.get("skippedVerses", []))
    target_max = structure.get("maxVerses", {})

    for item in flagged:
        book = item["book"]
        ch = int(item["chapter"])
        label = f"{book} {ch}"
        if proposals_dir is None or not item["targetMax"]:
            pending_chapters.append(label)
            continue

        wa_path = proposals_dir / f"{book}_{ch}.worker_a.json"
        wb_path = proposals_dir / f"{book}_{ch}.worker_b.json"
        if not wa_path.exists() or not wb_path.exists():
            pending_chapters.append(label)
            continue

        if wa_path.samefile(wb_path):
            raise ValueError("Supply two independent worker files")
        wa = adjudicate_mod.load_response(wa_path.read_text(encoding="utf-8"))
        wb = adjudicate_mod.load_response(wb_path.read_text(encoding="utf-8"))
        _assert_no_text_keys(wa, str(wa_path))
        _assert_no_text_keys(wb, str(wb_path))

        ch_max = int(target_max[book][ch - 1])
        expected_verses = [
            f"{book} {ch}:{v}"
            for v in range(1, ch_max + 1)
            if f"{book} {ch}:{v}" not in skipped_set
        ]
        if anchors is None:
            anchors = {f"{b} {c}:{v}" for b, counts in base_max.items()
                       for c, n in enumerate(counts, 1) if n > 0 for v in range(n + 1)}
        adj = adjudicate_mod.adjudicate(wa, wb, expected_verses, anchors)
        decision = adj["decision"]

        if decision == "consensus":
            try:
                rules, abstentions = apply_mod.chapter_rules(adj, target_max, base_max)
                # Identities disappear from compact profiles, but their inverse
                # coordinates must still be reserved across accepted chapters.
                targets = set()
                for row in adj["alignments"]:
                    for ref in row["targets"]:
                        whole = ref.rstrip("abcdefghijklmnopqrstuvwxyz")
                        part = ref[len(whole):]
                        prior = claimed_anchors.get(whole)
                        if prior and (not part or "" in prior or part in prior):
                            raise ValueError("Another chapter already claims an anchor coordinate")
                        targets.add((whole, part))
                draft, added = apply_mod.apply_consensus_to_profile(
                    draft, {"status": "consensus", "mappings": rules}, base_maxima=base_max)
            except ValueError as exc:
                rejected_chapters.append({"chapter": label, "decision": "rejected_unrepresentable",
                                          "reason": str(exc)})
            else:
                for whole, part in targets:
                    claimed_anchors.setdefault(whole, set()).add(part)
                if abstentions:
                    draft.setdefault("unmapped", []).extend(abstentions)
                abstention_count += len(abstentions)
                applied_rule_count += added
                consensus_chapters.append(label)
                continue
        elif decision == "dispute":
            disputed_chapters.append({"chapter": label, **adj})
        else:
            rejected_chapters.append({"chapter": label, **adj})

    # Only accepted chapters can release an initial chapter guard. The worker
    # contract excludes gaps, so agreement cannot establish why a marker is missing.
    accepted = set(consensus_chapters)
    draft["unmapped"] = [entry for entry in draft["unmapped"] if entry["ref"] not in accepted]
    for ref in sorted(skipped_set):
        label, verse = ref.split(":")
        if label not in accepted:
            continue
        book, ch = label.split()
        limits = base_max.get(book, [])
        in_parent = int(ch) <= len(limits) and int(verse) <= limits[int(ch) - 1]
        draft["unmapped"].append({
            "ref": ref, "side": "both" if in_parent else "source",
            "reason": "unverified_structural_delta",
            "note": "Skipped marker requires independent omission evidence.",
        })

    return {
        "profile": draft,
        "report": {
            "profileId": profile_id,
            "fingerprint": analysis["fingerprint"],
            "recommendedBaseScheme": chosen_base_id,
            "bestSchemes": analysis["bestSchemes"],
            "skippedVerses": analysis["skippedVerses"],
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
                "consensusAbstentionCount": abstention_count,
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

    try:
        if args.source_dir is not None:
            ext = _load_tool("extract_structure", "tools/extract_structure.py")
            structure = ext.extract_structure(args.source_dir)
        else:
            structure = read_json(args.structure)

        outcome = run_pilot(
            structure=structure,
            profile_id=args.profile_id,
            abbreviation=args.abbreviation,
            language=args.language,
            name=args.name,
            base_scheme_override=args.base_scheme,
            proposals_dir=args.proposals_dir,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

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
