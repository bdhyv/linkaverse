#!/usr/bin/env python3
"""Propagate a verified consensus artifact across all profiles sharing a SHA-256 fingerprint.

Uses tools/swarm/apply_consensus.py to merge verified structural mappingOverrides
idempotently into every profile in registry/profiles/ whose fingerprint matches
the specified fingerprint (or representative profile).

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_apply():
    spec = importlib.util.spec_from_file_location(
        "apply_consensus", REPO_ROOT / "tools/swarm/apply_consensus.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--consensus", type=Path, required=True, help="Adjudicated consensus JSON file")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--fingerprint", type=str, help="Target SHA-256 structural fingerprint")
    group.add_argument("--representative", type=Path, help="Representative profile JSON to read fingerprint from")
    parser.add_argument("--profiles-dir", type=Path, default=REPO_ROOT / "registry/profiles")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    target_fp = args.fingerprint
    if args.representative is not None:
        rep = json.loads(args.representative.read_text(encoding="utf-8"))
        target_fp = rep.get("fingerprint")
        if not target_fp:
            sys.stderr.write(f"Error: {args.representative} has no fingerprint.\n")
            return 1

    consensus = json.loads(args.consensus.read_text(encoding="utf-8"))
    apply_mod = _load_apply()

    matched = 0
    updated_files = 0
    for path in sorted(args.profiles_dir.glob("*.json")):
        profile = json.loads(path.read_text(encoding="utf-8"))
        if profile.get("fingerprint") != target_fp:
            continue
        matched += 1
        updated, changed = apply_mod.apply_consensus_to_profile(profile, consensus)
        if changed > 0:
            updated_files += 1
            if not args.dry_run:
                path.write_text(
                    json.dumps(updated, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )

    print(
        f"Fingerprint {target_fp}: matched {matched} profile(s), "
        f"updated {updated_files} (dry_run={args.dry_run})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
