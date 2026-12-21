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
from typing import Any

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
ANCHOR = re.compile(r"[A-Z0-9]{3} [1-9][0-9]*:(?:0|[1-9][0-9]*)(?:[a-z]+|-[1-9][0-9]*)?")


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
    for idx, row in enumerate(alignments):
        if not isinstance(row, dict):
            errors.append(f"row {idx}: expected an alignment object")
            continue
        src = row.get("source")
        targets = row.get("targets")
        kind = row.get("kind")
        if not isinstance(src, str) or not ANCHOR.fullmatch(src):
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
        if not all(isinstance(t, str) and ANCHOR.fullmatch(t) for t in targets):
            errors.append(f"row {idx}: invalid anchor coordinate")
            continue
        if len(set(targets)) != len(targets):
            errors.append(f"row {idx}: duplicate anchor coordinate")
        if kind == "exact" and targets != [src]:
            errors.append(f"row {idx}: exact requires one identical anchor coordinate")
        if kind in EMPTY_TARGET_KINDS and targets:
            errors.append(f"row {idx}: absent/unmapped kind {kind!r} must have empty targets")
        if kind not in EMPTY_TARGET_KINDS and not targets:
            errors.append(f"row {idx}: non-absent kind {kind!r} has empty targets")
        if valid_anchor_verses is not None:
            for t in targets:
                base_ref = t.rstrip("abcdefghijklmnopqrstuvwxyz")
                if t not in valid_anchor_verses and base_ref not in valid_anchor_verses:
                    errors.append(f"row {idx}: anchor target {t!r} outside valid anchor verses")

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
            or not all(isinstance(ref, str) and ANCHOR.fullmatch(ref) for ref in expected_target_verses)
            or len(set(expected_target_verses)) != len(expected_target_verses)):
        return {"decision": "rejected_invalid_output",
                "manifestErrors": ["Expected a nonempty list of distinct source coordinates"]}
    target_set = set(expected_target_verses)
    if valid_anchor_verses is not None and not isinstance(valid_anchor_verses, set):
        if (not isinstance(valid_anchor_verses, list)
                or not all(isinstance(ref, str) and ANCHOR.fullmatch(ref) for ref in valid_anchor_verses)):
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

    map_a = canonicalize(worker_a)
    map_b = canonicalize(worker_b)
    disputes: list[dict[str, Any]] = []
    for ref in expected_target_verses:
        if map_a[ref] != map_b[ref]:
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
        }

    return {
        "decision": "consensus",
        "tier": "tier_1_llm_verified",
        "verifiedCount": len(expected_target_verses),
        "alignments": [
            {
                "source": ref,
                "targets": list(map_a[ref][0]),
                "kind": map_a[ref][1],
            }
            for ref in expected_target_verses
        ],
    }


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

    wa = json.loads(args.worker_a.read_text(encoding="utf-8"))
    wb = json.loads(args.worker_b.read_text(encoding="utf-8"))
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    res = adjudicate(wa, wb, manifest["targetVerses"], manifest.get("anchorVerses"))

    rendered = json.dumps(res, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
    else:
        sys.stdout.write(rendered)
    return 0 if res["decision"] == "consensus" else 2


if __name__ == "__main__":
    raise SystemExit(main())
