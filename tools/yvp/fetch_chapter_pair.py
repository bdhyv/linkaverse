#!/usr/bin/env python3
"""Fetch a side-by-side chapter block pair from YouVersion Platform API for LLM alignment.

Writes verse-numbered comparison blocks ONLY into the gitignored .cache/ directory
(or stdout) for local LLM verse-to-verse verification. Never commit fetched Scripture
text to this repository.

Requires YVP_APP_KEY in the environment. Zero external dependencies.
"""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import sys
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.youversion.com"

VERSE_SPAN_RE = re.compile(r'<span\b[^>]*\bclass="yv-v"[^>]*>')
ATTR_V_RE = re.compile(r'\bv="([^"]+)"')
ATTR_EV_RE = re.compile(r'\bev="([^"]+)"')
TAG_RE = re.compile(r"<[^>]+>")
LABEL_SPAN_RE = re.compile(r'<span\s+class="yv-vlbl">[^<]*</span>')
NOTE_SPAN_RE = re.compile(r'<span\s+class="yv-n"[^>]*>.*?</span>', re.DOTALL)


def _format_span_label(span_tag: str) -> str:
    m_v = ATTR_V_RE.search(span_tag)
    if not m_v:
        return ""
    v = m_v.group(1).strip()
    m_ev = ATTR_EV_RE.search(span_tag)
    if m_ev:
        ev = m_ev.group(1).strip()
        if ev and ev != v and "-" not in v:
            return f"{v}-{ev}"
    return v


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


def extract_verse_blocks(passage_html: str, book: str, chapter: int) -> list[dict[str, str]]:
    """Parse YVP passage HTML into clean ordered {ref, text} verse blocks.

    Handles both single-verse spans (<span class="yv-v" v="12">) and bridged
    verse spans (<span class="yv-v" ev="13" v="12">).
    """
    cleaned = NOTE_SPAN_RE.sub("", passage_html)
    matches = list(VERSE_SPAN_RE.finditer(cleaned))
    verses: list[dict[str, str]] = []
    # Preamble before the first verse span (e.g. Psalm superscription)
    preamble_raw = cleaned[: matches[0].start()] if matches else cleaned
    preamble = re.sub(r"\s+", " ", html_lib.unescape(TAG_RE.sub(" ", preamble_raw))).strip()
    if book == "PSA" and preamble:
        verses.append({"ref": f"{book} {chapter}:0", "text": preamble})

    for idx, match in enumerate(matches):
        vnum = _format_span_label(match.group(0))
        if not vnum:
            continue
        start = match.end()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(cleaned)
        chunk = LABEL_SPAN_RE.sub("", cleaned[start:end])
        text = re.sub(r"\s+", " ", html_lib.unescape(TAG_RE.sub(" ", chunk))).strip()
        verses.append({"ref": f"{book} {chapter}:{vnum}", "text": text})
    return verses


def fetch_chapters(
    bible_id: int,
    book: str,
    chapters: list[int],
    app_key: str,
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    for ch in chapters:
        payload = fetch_passage_html(bible_id, f"{book}.{ch}", app_key)
        out.extend(extract_verse_blocks(payload.get("content", ""), book, ch))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target-id", type=int, required=True, help="Target YVP Bible ID")
    parser.add_argument(
        "--anchor-id",
        type=int,
        default=3034,
        help="Anchor YVP Bible ID (default: 3034 BSB)",
    )
    parser.add_argument("--book", required=True, help="USFM 3-letter book code, e.g. PSA, MAL")
    parser.add_argument(
        "--chapters",
        required=True,
        help="Comma-separated chapter numbers, e.g. '51' or '3,4' for boundary shifts",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Output JSON path (must live under .cache/ so Scripture text is never committed).",
    )
    args = parser.parse_args(argv)

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write("Error: set YVP_APP_KEY in your environment.\n")
        return 1

    book = args.book.upper().strip()
    chapters = [int(c.strip()) for c in args.chapters.split(",") if c.strip()]

    packet = {
        "purpose": "Temporary verse-block comparison for structural versification alignment only. Do not commit.",
        "book": book,
        "chapters": chapters,
        "targetBibleId": args.target_id,
        "anchorBibleId": args.anchor_id,
        "targetVerses": fetch_chapters(args.target_id, book, chapters, app_key),
        "anchorVerses": fetch_chapters(args.anchor_id, book, chapters, app_key),
    }

    rendered = json.dumps(packet, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(rendered, encoding="utf-8")
        print(
            f"Wrote comparison packet to {args.out} "
            f"(target={len(packet['targetVerses'])} verses, anchor={len(packet['anchorVerses'])} verses)"
        )
    else:
        sys.stdout.write(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
