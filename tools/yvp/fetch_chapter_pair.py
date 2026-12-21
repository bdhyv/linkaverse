#!/usr/bin/env python3
"""Fetch a side-by-side chapter block pair from YouVersion Platform API for LLM alignment.

Writes verse-numbered comparison blocks ONLY into the repository's ignored .cache/
directory. Standard output contains only a structural summary.

Requires YVP_APP_KEY in the environment. Zero external dependencies.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from passage_markers import extract_verse_blocks
from witness_packets import cache_path, checked_verses, write_packet

API_BASE = "https://api.youversion.com"

def fetch_passage_html(bible_id: int, usfm: str, app_key: str) -> dict[str, Any]:
    req = urllib.request.Request(
        f"{API_BASE}/v1/bibles/{bible_id}/passages/{usfm}?format=html",
        headers={
            "X-YVP-App-Key": app_key,
            "Accept": "application/json",
            "User-Agent": "linkaverse-compare/0.1",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_chapters(
    bible_id: int,
    book: str,
    chapters: list[int],
    app_key: str,
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for ch in chapters:
        payload = fetch_passage_html(bible_id, f"{book}.{ch}", app_key)
        if not isinstance(payload, dict) or not isinstance(payload.get("content"), str):
            raise ValueError("Missing chapter markup")
        verses = extract_verse_blocks(payload["content"], book, ch)
        out.extend(checked_verses(verses, book=book, chapters=[ch]))
    return out


def chapter_list(value: str) -> list[int]:
    parts = [c.strip() for c in value.split(",")]
    if not all(re.fullmatch("[1-9][0-9]*", c) for c in parts):
        raise argparse.ArgumentTypeError("Expected positive chapter numbers separated by commas")
    chapters = list(map(int, parts))
    if chapters != sorted(set(chapters)):
        raise argparse.ArgumentTypeError("Chapters must be distinct and increasing")
    return chapters


def book_code(value: str) -> str:
    book = value.upper().strip()
    if not re.fullmatch("[A-Z0-9]{3}", book):
        raise argparse.ArgumentTypeError("Expected a three-character book code")
    return book


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-id", type=int, required=True, help="Target YVP Bible ID")
    parser.add_argument(
        "--anchor-id",
        type=int,
        default=3034,
        help="Anchor YVP Bible ID (default: 3034 BSB)",
    )
    parser.add_argument("--book", type=book_code, required=True, help="Target USFM book code")
    parser.add_argument("--anchor-book", type=book_code, help="Anchor book (default: same as target)")
    parser.add_argument(
        "--chapters",
        type=chapter_list,
        required=True,
        help="Comma-separated chapter numbers, e.g. '51' or '3,4' for boundary shifts",
    )
    parser.add_argument("--anchor-chapters", type=chapter_list,
                        help="Independent anchor chapter window (default: same as target)")
    parser.add_argument(
        "--out",
        type=Path,
        required=True,
        help="Output JSON path (must live under .cache/ so Scripture text is never committed).",
    )
    args = parser.parse_args(argv)
    if min(args.target_id, args.anchor_id) < 1 or args.target_id == args.anchor_id:
        parser.error("Choose two distinct positive Bible IDs")
    try:
        destination = cache_path(args.out)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write("Error: set YVP_APP_KEY in your environment.\n")
        return 1

    anchor_book = args.anchor_book or args.book
    anchor_chapters = args.anchor_chapters or args.chapters
    try:
        packet = {
            "purpose": "Temporary verse-block comparison for structural versification alignment only. Do not commit.",
            "book": args.book,
            "chapters": args.chapters,
            "anchorBook": anchor_book,
            "anchorChapters": anchor_chapters,
            "targetBibleId": args.target_id,
            "anchorBibleId": args.anchor_id,
            "targetVerses": fetch_chapters(args.target_id, args.book, args.chapters, app_key),
            "anchorVerses": fetch_chapters(args.anchor_id, anchor_book, anchor_chapters, app_key),
        }
        write_packet(destination, packet)
    except urllib.error.HTTPError as exc:
        exc.close()
        parser.exit(1, f"Chapter request failed: HTTP {exc.code}\n")
    except (OSError, ValueError, TypeError):
        parser.exit(1, "Could not read a complete ordered chapter pair or save it in .cache/\n")
    print(f"Wrote comparison packet to {destination} "
          f"(target={len(packet['targetVerses'])} verses, anchor={len(packet['anchorVerses'])} verses)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
