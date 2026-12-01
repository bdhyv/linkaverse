#!/usr/bin/env python3
"""Apply adjudicated swarm consensus rules into a TranslationProfile's mappingOverrides.

Reads a consensus JSON artifact emitted by tools/swarm/adjudicate.py (must have
status == "consensus"), verifies that no Scripture text keys are present and that
all verse spans parse cleanly, and merges the rules into the target profile's
mappingOverrides idempotently.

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

from linkaverse.ref import parse_span  # noqa: E402

FORBIDDEN_KEYS = {"text", "verseText", "content", "scripture", "html"}
ALLOWED_KINDS = {
    "parallel_range",
    "renumber",
    "renumbered",
    "split",
    "merged",
    "partial",
    "cross_book",
    "omitted",
}


def _assert_no_text_keys(obj: Any, path: str = "$") -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                raise ValueError(f"Forbidden text key {k!r} at {path}")
            _assert_no_text_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            _assert_no_text_keys(item, f"{path}[{i}]")


def apply_consensus_to_profile(
    profile: dict[str, Any],
    consensus: dict[str, Any],
) -> tuple[dict[str, Any], int]:
    """Merge verified consensus mapping rules into a TranslationProfile dict.

    Returns (updated_profile, added_or_updated_count).
    """
    _assert_no_text_keys(consensus)
    if consensus.get("status") != "consensus":
        raise ValueError(
            f"Refusing to apply non-consensus artifact (status={consensus.get('status')!r})"
        )

    existing: list[dict[str, Any]] = list(profile.get("mappingOverrides", []))
    by_source: dict[str, dict[str, Any]] = {
        parse_span(r["source"]).format(): r for r in existing
    }

    changed = 0
    for rule in consensus.get("mappings", []):
        src = parse_span(rule["source"]).format()
        dst = parse_span(rule["target"]).format()
        kind = rule.get("kind", "renumbered")
        if kind not in ALLOWED_KINDS:
            raise ValueError(f"Unsupported mapping kind: {kind!r}")
        if src == dst and kind in ("renumber", "renumbered", "parallel_range"):
            # Skip identity mappings so profiles stay compact
            continue
        entry: dict[str, Any] = {
            "source": src,
            "target": dst,
            "kind": "renumbered" if kind == "renumber" else kind,
        }
        if rule.get("note"):
            entry["note"] = str(rule["note"])
        if by_source.get(src) != entry:
            by_source[src] = entry
            changed += 1

    updated = dict(profile)
    updated["mappingOverrides"] = [by_source[k] for k in sorted(by_source.keys())]
    return updated, changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True, help="Target registry/profiles/<id>.json")
    parser.add_argument("--consensus", type=Path, required=True, help="Adjudicated consensus JSON file")
    parser.add_argument("--dry-run", action="store_true", help="Validate and report changes without writing")
    args = parser.parse_args(argv)

    profile = json.loads(args.profile.read_text(encoding="utf-8"))
    consensus = json.loads(args.consensus.read_text(encoding="utf-8"))
    updated, changed = apply_consensus_to_profile(profile, consensus)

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
