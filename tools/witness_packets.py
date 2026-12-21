"""Private witness packet storage and printed-marker validation."""

from __future__ import annotations

import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]
PREFIX = r"[A-Z0-9]{3} [1-9][0-9]*:"
MARKER = re.compile(rf"({PREFIX})(0|[1-9][0-9]*)(?:-([1-9][0-9]*))?")


def cache_path(path: Path) -> Path:
    cache = ROOT / ".cache"
    resolved = path.resolve()
    if cache.is_symlink() or path.is_symlink() or cache not in resolved.parents:
        raise ValueError("Files containing verse blocks must be under the repository .cache/")
    if resolved.exists() and not resolved.is_file():
        raise ValueError("Expected a regular cache file")
    return resolved


def write_packet(path: Path, packet: dict) -> None:
    """Replace only after a complete, owner-only JSON file has been closed."""
    destination = cache_path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent, delete=False)
    pending = Path(temp.name)
    try:
        with temp:
            json.dump(packet, temp, ensure_ascii=False)
            temp.write("\n")
        pending.replace(destination)
    finally:
        pending.unlink(missing_ok=True)


def checked_verses(rows, *, book=None, chapters=None):
    """Return just ordered ref/text pairs. Never echo malformed input in errors."""
    if not isinstance(rows, list) or not rows:
        raise ValueError("Empty comparison window")
    if chapters is not None and (not isinstance(chapters, list)
            or any(type(c) is not int or c < 1 for c in chapters)):
        raise ValueError("Invalid chapter window")
    verses = []
    observed = []
    previous_end = -1
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Invalid verse block")
        ref, text = row.get("ref"), row.get("text")
        marker = MARKER.fullmatch(ref) if isinstance(ref, str) else None
        if not marker:
            raise ValueError("Invalid chapter or verse marker")
        prefix, first, last = marker.groups()
        if book is None:
            book = prefix[:3]
        if prefix[:3] != book:
            raise ValueError("Unexpected book in comparison window")
        chapter = int(prefix[4:-1])
        if not observed or chapter != observed[-1]:
            if observed and chapter < observed[-1]:
                raise ValueError("Unordered chapters in comparison window")
            observed.append(chapter)
            previous_end = -1
        low, high = int(first), int(last or first)
        if low <= previous_end or (last and high <= low):
            raise ValueError("Unordered or overlapping verse markers")
        previous_end = high
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty verse block in the comparison window")
        verses.append({"ref": ref, "text": text})
    if chapters is not None and observed != chapters:
        raise ValueError("Printed chapters differ from the requested window")
    return verses
