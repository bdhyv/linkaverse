"""Check or repair chapter limits from each edition's own printed verse bridges.

Offline by default. --apply only repairs an index maximum equal to the start of
a terminal bridge. It never adds a bridge, a mapping, or a chapter review.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages/python"))
from linkaverse.model import NT_27_BOOKS, PROTESTANT_66_BOOKS

BRIDGE = re.compile(r"([A-Z0-9]{3}) ([1-9][0-9]*):(0|[1-9][0-9]*)-([1-9][0-9]*)")


def compute_fingerprint(max_verses: dict[str, list[int]]) -> str:
    canonical = json.dumps(max_verses, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


@lru_cache(maxsize=None)
def scheme_maxima(scheme_id: str) -> dict[str, list[int]]:
    """Shared read-only base tables for the batch probes."""
    path = ROOT / "data/compiled/schemes" / f"{scheme_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))["maxVerses"]


def reconstruct_profile_max_verses(profile: dict, base: dict[str, list[int]]) -> dict[str, list[int]]:
    """Reconstruct the count table encoded by the profile, restricted to its canon."""
    canon = profile.get("canon", {})
    books = {"nt_only": NT_27_BOOKS, "protestant_66": PROTESTANT_66_BOOKS,
             "custom": canon.get("books", [])}.get(canon.get("type"), base)
    overrides = profile.get("maxVerseOverrides", {})
    maxima = {}
    for book in books:
        counts = list(base.get(book, []))
        for ch_str, value in overrides.get(book, {}).items():
            ch = int(ch_str)
            if ch < 1:
                raise ValueError(f"Invalid chapter: {book} {ch}")
            if ch > len(counts):
                counts.extend([0] * (ch - len(counts)))
            counts[ch - 1] = value
        while counts and counts[-1] == 0:
            counts.pop()
        if counts:
            maxima[book] = counts
    return maxima


def terminal_extensions(bridges: list[str], maxima: dict[str, list[int]]) -> dict[tuple[str, int], int]:
    """Validate all spans before changing anything. Reject gaps, overlaps and missing chapters."""
    if not isinstance(bridges, list):
        raise ValueError("bridges must be an array")
    spans = []
    for ref in bridges:
        match = BRIDGE.fullmatch(ref) if isinstance(ref, str) else None
        if not match:
            raise ValueError("Invalid printed verse bridge")
        spans.append((match[1], int(match[2]), int(match[3]), int(match[4])))

    extensions = {}
    previous_end = {}
    for book, ch, start, end in sorted(spans):
        counts = maxima.get(book, [])
        limit = counts[ch - 1] if ch <= len(counts) else 0
        ref = f"{book} {ch}:{start}-{end}"
        if start >= end or start <= previous_end.get((book, ch), -1):
            raise ValueError(f"Reversed, empty or overlapping bridge: {ref}")
        if limit <= 0 or start > limit or start < limit < end:
            raise ValueError(f"Bridge {ref} conflicts with chapter maximum {limit}")
        if start == limit:
            extensions[book, ch] = end
        previous_end[book, ch] = end
    return extensions


def normalize_profile(profile: dict, base: dict[str, list[int]], *,
                      only: set[tuple[str, int]] | None = None) -> dict[tuple[str, int], int]:
    """Extend to the printed end, not necessarily the base maximum."""
    maxima = reconstruct_profile_max_verses(profile, base)
    changes = terminal_extensions(profile.get("bridges", []), maxima)
    if only is not None:
        changes = {key: end for key, end in changes.items() if key in only}
    if not changes:
        return changes

    # A partial book may end before its base book. Older sparse profiles
    # cannot express that tail. Never manufacture a new full-book fingerprint.
    reproducible = profile.get("fingerprint") == compute_fingerprint(maxima)
    overrides = profile.setdefault("maxVerseOverrides", {})
    for (book, ch), end in changes.items():
        maxima[book][ch - 1] = end
        counts = base.get(book, [])
        if ch <= len(counts) and counts[ch - 1] == end:
            del overrides[book][str(ch)]
            if not overrides[book]:
                del overrides[book]
        else:
            overrides.setdefault(book, {})[str(ch)] = end
    if reproducible:
        profile["fingerprint"] = compute_fingerprint(maxima)
    return changes


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-dir", type=Path, default=ROOT / "registry/profiles")
    parser.add_argument("--apply", action="store_true", help="Write the reported corrections")
    args = parser.parse_args(argv)
    if not args.profiles_dir.is_dir():
        parser.error("Expected a profiles directory")
    pending = []
    for path in sorted(args.profiles_dir.glob("yvp-*.json")):
        profile = json.loads(path.read_text(encoding="utf-8"))
        old = profile.get("fingerprint")
        try:
            changes = normalize_profile(profile, scheme_maxima(profile["baseScheme"]))
        except ValueError as exc:
            parser.error(f"{path.name}: {exc}")
        if changes:
            detail = ", ".join(f"{b} {ch}={v}" for (b, ch), v in changes.items())
            suffix = " (retained source fingerprint)" if profile.get("fingerprint") == old else ""
            print(f"{path.stem}: {detail}{suffix}")
            pending.append((path, profile, len(changes)))
    if args.apply:
        for path, profile, _ in pending:
            path.write_text(json.dumps(profile, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{sum(n for _, _, n in pending)} terminal bounds across {len(pending)} profiles")
    return int(bool(pending) and not args.apply)


if __name__ == "__main__":
    sys.exit(main())
