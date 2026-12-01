#!/usr/bin/env python3
"""Group extracted YVP profiles into a JSON worklist by chapter-count fingerprint.

The first profile ID in lexical order represents each cluster. The fingerprint
from extract_profile.py covers per-chapter verse maxima. Omissions, bridges and
verse alignments still need edition-specific evidence.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


PROFILES_DIR = Path(__file__).resolve().parents[2] / "registry/profiles"


def cluster_profiles(directory: Path) -> list[dict]:
    if not directory.is_dir():
        raise ValueError(f"{directory}: expected a profiles directory")

    groups: dict[str, list[str]] = {}
    for path in sorted(directory.glob("yvp-*.json")):
        try:
            profile = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if not isinstance(profile, dict) or profile.get("id") != path.stem:
            raise ValueError(f"{path}: profile id must match the filename")
        fingerprint = profile.get("fingerprint")
        if not isinstance(fingerprint, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", fingerprint):
            raise ValueError(f"{path}: expected a SHA-256 fingerprint from extract_profile.py")
        groups.setdefault(fingerprint, []).append(path.stem)

    return [
        {"fingerprint": fingerprint, "representative": members[0], "profiles": members}
        for fingerprint, members in sorted(groups.items())
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-dir", type=Path, default=PROFILES_DIR,
                        help="directory of extracted profiles (default: registry/profiles)")
    args = parser.parse_args()
    try:
        clusters = cluster_profiles(args.profiles_dir)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    print(json.dumps(clusters, indent=2))


if __name__ == "__main__":
    main()
