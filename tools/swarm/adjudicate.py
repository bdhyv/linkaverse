#!/usr/bin/env python3
"""Deterministic adjudicator for dual-worker LLM chapter alignments.

Compares two independent worker alignment JSON files against known chapter
verse lists. Verifies schema, bounds, full target-chapter coverage, and exact
worker agreement. Emits either a tier_1_llm_verified consensus result or a
structured dispute payload ready for data/disputes/.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, NamedTuple

VALID_KINDS = {
    "exact",
    "renumbered",
    "split",
    "merged",
    "partial",
    "absent_textual_variant",
    "absent_canon",
    "unmapped",
}
EMPTY_TARGET_KINDS = {"absent_textual_variant", "absent_canon", "unmapped"}
ANCHOR = re.compile(r"([A-Z0-9]{3}) ([1-9][0-9]*):(0|[1-9][0-9]*)(?:([a-z]+)|-([1-9][0-9]*))?")
CHECK_FIELDS = ("adjacentCheck", "boundaryCheck")
REVIEW_FIELDS = ("confidence", *CHECK_FIELDS)
CHECK_RESULTS = {"verified", "ambiguous", "insufficient_context"}


class _Marker(NamedTuple):
    book: str
    chapter: int
    first: int
    last: int
    part: str


def _marker(ref: str) -> _Marker | None:
    match = ANCHOR.fullmatch(ref) if isinstance(ref, str) else None
    if not match:
        return None
    book, chapter, first, part, last = match.groups()
    try:
        marker = _Marker(book, int(chapter), int(first), int(last or first), part or "")
    except ValueError:
        return None
    return None if last and marker.last <= marker.first else marker


def _disjoint(markers: list[_Marker]) -> bool:
    """Check intervals without expanding bridges. Different parts may share a verse."""
    ordered = sorted(markers)
    for left, right in zip(ordered, ordered[1:]):
        if left[:2] == right[:2] and left.last >= right.first:
            if not (left.part and right.part and left.part != right.part):
                return False
    return True


def _valid_manifest(refs: list[str] | set[str], *, source: bool = False) -> bool:
    # The draft runner supplies a whole scheme as a set of plain points.
    # Avoid sorting that entire scheme for every chapter.
    if isinstance(refs, set) and all(isinstance(r, str) and ANCHOR.fullmatch(r)
                                     and "-" not in r and r[-1].isdigit() for r in refs):
        return True
    markers = []
    for ref in refs:
        marker = _marker(ref)
        if not marker or (source and markers and marker[:2] != markers[0][:2]):
            return False
        markers.append(marker)
    return _disjoint(markers)


def _consecutive(left: _Marker, right: _Marker, anchors: set[str] | None) -> bool:
    if left.book != right.book:
        return False
    if left.chapter == right.chapter:
        return left.last + 1 == right.first
    if anchors is None or right.chapter != left.chapter + 1 or right.first > 1:
        return False
    # A cross-chapter span must finish the first chapter, not skip its tail.
    prefix = f"{left.book} {left.chapter}:"
    for ref in anchors:
        if isinstance(ref, str) and ref.startswith(prefix):
            marker = _marker(ref)
            if not marker or marker.last > left.last:
                return False
    return True


def check_evidence(row: dict[str, Any]) -> None:
    confidence = row.get("confidence")
    if type(confidence) is not int or not 0 <= confidence <= 100:
        raise ValueError("Worker confidence must be an integer from 0 to 100")
    for key in CHECK_FIELDS:
        if not isinstance(row.get(key), str) or row[key] not in CHECK_RESULTS:
            raise ValueError(f"Invalid worker {key}")


def validate_worker(
    worker: dict[str, Any],
    expected_target_verses: set[str],
    valid_anchor_verses: set[str] | None,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(worker, dict):
        return ["expected a worker object"]
    alignments = worker.get("alignments")
    if not isinstance(alignments, list):
        return ["missing or non-list 'alignments' field"]

    covered: set[str] = set()
    claims: list[_Marker] = []
    merges: dict[_Marker, list[_Marker]] = {}
    for idx, row in enumerate(alignments):
        if not isinstance(row, dict):
            errors.append(f"row {idx}: expected an alignment object")
            continue
        if any(key in row for key in REVIEW_FIELDS):
            try:
                check_evidence(row)
            except ValueError as exc:
                errors.append(f"row {idx}: {exc}")
        src = row.get("source")
        targets = row.get("targets")
        kind = row.get("kind")
        source = _marker(src)
        if not source:
            errors.append(f"row {idx}: invalid source coordinate")
            continue
        if src not in expected_target_verses:
            errors.append(f"row {idx}: source {src!r} is outside expected target chapter verses")
        if src in covered:
            errors.append(f"row {idx}: duplicate source {src!r}")
        covered.add(src)
        if not isinstance(kind, str) or kind not in VALID_KINDS:
            errors.append(f"row {idx}: invalid kind")
            continue
        if not isinstance(targets, list):
            errors.append(f"row {idx}: 'targets' must be a list")
            continue
        points = [_marker(t) for t in targets]
        if None in points:
            errors.append(f"row {idx}: invalid anchor coordinate")
            continue
        if len(set(targets)) != len(targets):
            errors.append(f"row {idx}: duplicate anchor coordinate")
        if kind == "exact" and targets != [src]:
            errors.append(f"row {idx}: exact requires one identical anchor coordinate")
        if kind == "renumbered" and (len(targets) != 1 or targets == [src]):
            errors.append(f"row {idx}: renumbered requires one changed anchor coordinate")
        if kind == "split" and len(targets) < 2:
            errors.append(f"row {idx}: split requires multiple anchor coordinates")
        if kind in ("renumbered", "merged") and (source.part or any(p.part for p in points)):
            errors.append(f"row {idx}: use partial for subverse assignments")
        if kind == "partial" and not any(p.part or p.first != p.last for p in [source, *points]):
            errors.append(f"row {idx}: partial requires a verse part or a printed bridge")
        if any(not _consecutive(a, b, valid_anchor_verses) for a, b in zip(points, points[1:])):
            errors.append(f"row {idx}: targets do not form one ordered contiguous range")
        if any(p.part for p in points[1:-1]):
            errors.append(f"row {idx}: internal verse parts would be lost in a range")
        if kind in EMPTY_TARGET_KINDS and targets:
            errors.append(f"row {idx}: absent/unmapped kind {kind!r} must have empty targets")
        if kind not in EMPTY_TARGET_KINDS and not targets:
            errors.append(f"row {idx}: non-absent kind {kind!r} has empty targets")
        if valid_anchor_verses is not None:
            for t in targets:
                base_ref = t.rstrip("abcdefghijklmnopqrstuvwxyz")
                if t not in valid_anchor_verses and base_ref not in valid_anchor_verses:
                    errors.append(f"row {idx}: anchor target {t!r} outside valid anchor verses")
        if kind == "merged" and len(points) == 1:
            merges.setdefault(points[0], []).append(source)
        else:
            # Includes the historical one-source, many-target merged form.
            claims.extend(points)

    for target, sources in merges.items():
        sources.sort()
        if len(sources) < 2 or any(not _consecutive(a, b, None) for a, b in zip(sources, sources[1:])):
            errors.append("merged requires adjacent sources sharing one anchor")
        claims.append(target)
    if not _disjoint(claims):
        errors.append("overlapping anchor assignments outside a single merge")

    missing = sorted(expected_target_verses - covered)
    if missing:
        errors.append(f"uncovered target verses: {', '.join(missing)}")
    return errors


def canonicalize(worker: dict[str, Any]) -> dict[str, tuple[tuple[str, ...], str]]:
    out: dict[str, tuple[tuple[str, ...], str]] = {}
    for row in worker.get("alignments", []):
        out[row["source"]] = (tuple(row["targets"]), row["kind"])
    return out


def adjudicate(
    worker_a: dict[str, Any],
    worker_b: dict[str, Any],
    expected_target_verses: list[str],
    valid_anchor_verses: list[str] | set[str] | None = None,
) -> dict[str, Any]:
    if (not isinstance(expected_target_verses, list) or not expected_target_verses
            or not _valid_manifest(expected_target_verses, source=True)):
        return {"decision": "rejected_invalid_output",
                "manifestErrors": ["Expected distinct, non-overlapping source markers in one chapter"]}
    target_set = set(expected_target_verses)
    if valid_anchor_verses is not None and (
            not isinstance(valid_anchor_verses, (list, set)) or not _valid_manifest(valid_anchor_verses)):
        return {"decision": "rejected_invalid_output", "manifestErrors": ["Invalid anchor coordinates"]}
    anchor_set = set(valid_anchor_verses) if isinstance(valid_anchor_verses, list) else valid_anchor_verses

    err_a = validate_worker(worker_a, target_set, anchor_set)
    err_b = validate_worker(worker_b, target_set, anchor_set)
    if err_a or err_b:
        return {
            "decision": "rejected_invalid_output",
            "workerAErrors": err_a,
            "workerBErrors": err_b,
        }

    if "packetId" in worker_a or "packetId" in worker_b:
        packet_id = worker_a.get("packetId")
        if not isinstance(packet_id, str) or not packet_id or packet_id != worker_b.get("packetId"):
            return {"decision": "rejected_invalid_output", "inputErrors": ["Worker packet IDs differ"]}

    # Allow legacy proposals without checks, but never mix reviewed and
    # unchecked rows, including on the standalone and draft runner paths.
    workers = (worker_a, worker_b)
    reviewed = ["confidence" in row for worker in workers for row in worker["alignments"]]
    if any(reviewed) and not all(reviewed):
        return {"decision": "rejected_invalid_output", "inputErrors": ["Incomplete worker evidence"]}
    evidence = []
    uncertain = set()
    if all(reviewed):
        by_source = [{row["source"]: row for row in worker["alignments"]} for worker in workers]
        for ref in expected_target_verses:
            checks = [{key: rows[ref][key] for key in REVIEW_FIELDS} for rows in by_source]
            evidence.append({"source": ref, "workerA": checks[0], "workerB": checks[1]})
            if any(c[key] != "verified" for c in checks for key in CHECK_FIELDS):
                uncertain.add(ref)
    review = {"reviewChecks": evidence} if evidence else {}
    map_a = canonicalize(worker_a)
    map_b = canonicalize(worker_b)
    disputes: list[dict[str, Any]] = []
    for ref in expected_target_verses:
        if map_a[ref] != map_b[ref] or ref in uncertain:
            disputes.append(
                {
                    "source": ref,
                    "workerA": {"targets": list(map_a[ref][0]), "kind": map_a[ref][1]},
                    "workerB": {"targets": list(map_b[ref][0]), "kind": map_b[ref][1]},
                }
            )

    if disputes:
        return {
            "decision": "dispute",
            "tier": None,
            "disputeCount": len(disputes),
            "disputes": disputes,
            **review,
        }

    return {
        "decision": "consensus",
        "tier": "tier_1_llm_verified",
        "verifiedCount": len(expected_target_verses),
        "mappedCount": sum(bool(targets) for targets, _ in map_a.values()),
        "abstentionCount": sum(kind == "unmapped" for _, kind in map_a.values()),
        **review,
        "alignments": [
            {
                "source": ref,
                "targets": list(map_a[ref][0]),
                "kind": map_a[ref][1],
            }
            for ref in expected_target_verses
        ],
    }


def load_response(raw: str) -> Any:
    """Never let a later JSON field silently replace a worker's earlier decision."""
    def unique_fields(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("Duplicate JSON field in adjudication input")
        return obj

    return json.loads(raw, object_pairs_hook=unique_fields)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker-a", type=Path, required=True)
    parser.add_argument("--worker-b", type=Path, required=True)
    parser.add_argument(
        "--manifest",
        type=Path,
        required=True,
        help="JSON file with 'targetVerses' list and optional 'anchorVerses' list.",
    )
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        if args.worker_a.samefile(args.worker_b):
            raise ValueError("Supply two independent worker files")
        wa = load_response(args.worker_a.read_text(encoding="utf-8"))
        wb = load_response(args.worker_b.read_text(encoding="utf-8"))
        manifest = load_response(args.manifest.read_text(encoding="utf-8"))
        if not isinstance(manifest, dict):
            raise ValueError("Expected manifest object")
        if "anchorVerses" in manifest and not isinstance(manifest["anchorVerses"], list):
            raise ValueError("Expected anchorVerses list")
        res = adjudicate(wa, wb, manifest.get("targetVerses"), manifest.get("anchorVerses"))
    except (OSError, ValueError) as exc:
        res = {"decision": "rejected_invalid_output", "inputErrors": [str(exc)]}

    rendered = json.dumps(res, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0 if res["decision"] == "consensus" else 2


if __name__ == "__main__":
    raise SystemExit(main())
