#!/usr/bin/env python3
"""Live HTML-marker verifier for terminal verse bridges in YouVersion Platform profiles.

Many YVP profiles show a chapter maximum lower than their base scheme in `/index`
solely because the final verses are printed as a joined verse bridge (for example
`<span class="yv-v" v="40" ev="43">` in Genesis 36, where `/index` stops at 40).

This tool fetches chapter HTML from the public YouVersion Platform API, parses ONLY
numeric `<span class="yv-v" v="..." ev="...">` structural attributes (immediately
discarding all Scripture text in memory), and mechanically verifies:

1. Every printed in-chapter verse bridge (`v < ev`) with monotonic coverage.
2. Whether the chapter's terminal bridge covers `1..base_max` contiguously with zero
   unexplained gaps, proving the `/index` shortfall was a terminal bridge rather than
   missing verses (allowing safe removal of the stale `maxVerseOverrides` entry).

Requires `YVP_APP_KEY` in the environment. Zero external dependencies.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "packages/python"))
sys.path.insert(0, str(REPO_ROOT / "tools/yvp"))

from extract_profile import compute_fingerprint  # noqa: E402
from linkaverse.model import NT_27_BOOKS, PROTESTANT_66_BOOKS  # noqa: E402

API_BASE = "https://api.youversion.com"
SPAN_RE = re.compile(r'<span\b[^>]*\bclass="yv-v"[^>]*>')
V_ATTR_RE = re.compile(r'\bv="(\d+)(?:-(\d+))?"')
EV_ATTR_RE = re.compile(r'\bev="(\d+)"')


def analyze_chapter_html(
    html: str,
    book: str,
    chapter: int,
    index_max: int,
    base_max: int,
) -> dict[str, Any]:
    """Extract numeric verse-span structure from YVP chapter HTML (zero text retained)."""
    spans: list[tuple[int, int]] = []
    for match in SPAN_RE.finditer(html):
        tag = match.group(0)
        mv = V_ATTR_RE.search(tag)
        if not mv:
            continue
        v1 = int(mv.group(1))
        v2 = int(mv.group(2)) if mv.group(2) else v1
        mev = EV_ATTR_RE.search(tag)
        if mev:
            ev = int(mev.group(1))
            if ev > v2:
                v2 = ev
        if v1 < 1 or v2 < v1:
            continue
        spans.append((v1, v2))

    if not spans:
        return {
            "observedMax": 0,
            "bridges": [],
            "contiguous": False,
            "clearsTruncation": False,
        }

    # Deduplicate repeated spans (some HTML layouts repeat yv-v wrappers per paragraph)
    covered: set[int] = set()
    bridge_set: set[tuple[int, int]] = set()
    for v1, v2 in spans:
        covered.update(range(v1, v2 + 1))
        if v2 > v1:
            bridge_set.add((v1, v2))

    observed_max = max(covered)
    sorted_bridges = sorted(bridge_set)
    # Reject overlapping bridges
    non_overlapping: list[tuple[int, int]] = []
    last_end = 0
    for v1, v2 in sorted_bridges:
        if v1 > last_end:
            non_overlapping.append((v1, v2))
            last_end = v2

    bridges = [f"{book} {chapter}:{v1}-{v2}" for v1, v2 in non_overlapping]
    contiguous = covered == set(range(1, base_max + 1))
    has_terminal_bridge = any(
        v1 <= index_max < v2 and v2 == base_max for v1, v2 in non_overlapping
    )
    clears_truncation = (
        index_max < base_max
        and observed_max == base_max
        and contiguous
        and has_terminal_bridge
    )
    return {
        "observedMax": observed_max,
        "bridges": bridges,
        "contiguous": contiguous,
        "clearsTruncation": clears_truncation,
    }


def reconstruct_profile_max_verses(
    profile: dict[str, Any],
    base_max_verses: dict[str, list[int]],
) -> dict[str, list[int]]:
    """Reconstruct full per-book chapter maxima for deterministic fingerprint calculation."""
    canon = profile.get("canon", {})
    ctype = canon.get("type", "full")
    if ctype == "custom":
        books = set(canon.get("books", []))
    elif ctype == "protestant_66":
        books = set(PROTESTANT_66_BOOKS)
    elif ctype == "nt_only":
        books = set(NT_27_BOOKS)
    else:
        books = set(base_max_verses.keys())

    overrides = profile.get("maxVerseOverrides", {})
    books.update(overrides.keys())
    max_verses: dict[str, list[int]] = {}
    for book in sorted(books):
        counts = list(base_max_verses.get(book, []))
        for ch_str, val in overrides.get(book, {}).items():
            ch = int(ch_str)
            if ch > len(counts):
                counts.extend([0] * (ch - len(counts)))
            counts[ch - 1] = int(val)
        while counts and counts[-1] == 0:
            counts.pop()
        if counts:
            max_verses[book] = counts
    return max_verses


def fetch_chapter_html(bible_id: int, book: str, chapter: int, app_key: str) -> str:
    url = f"{API_BASE}/v1/bibles/{bible_id}/passages/{book}.{chapter}?format=html"
    for attempt in range(4):
        req = urllib.request.Request(
            url,
            headers={
                "X-YVP-App-Key": app_key,
                "Accept": "application/json",
                "User-Agent": "linkaverse-terminal-bridge-probe/0.1",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
                return str(payload.get("content") or "")
        except urllib.error.HTTPError as exc:
            if exc.code in (429, 500, 502, 503, 504) and attempt < 3:
                retry_after = exc.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else (1.5 * (2**attempt))
                time.sleep(min(wait, 15.0))
                continue
            raise
    raise RuntimeError(f"Exhausted retries for {bible_id} {book}.{chapter}")


def find_candidates(
    profiles_dir: Path,
    schemes: dict[str, dict[str, list[int]]],
    only_profiles: set[str] | None = None,
    only_chapters: set[tuple[str, int]] | None = None,
) -> list[dict[str, Any]]:
    """Find non-zero shorter-than-base chapters in YVP profiles."""
    candidates: list[dict[str, Any]] = []
    for path in sorted(profiles_dir.glob("yvp-*.json")):
        profile = json.loads(path.read_text(encoding="utf-8"))
        pid = profile["id"]
        if only_profiles and pid not in only_profiles:
            continue
        yvp_id = profile.get("externalIds", {}).get("youversion")
        if not isinstance(yvp_id, int) or yvp_id <= 0:
            continue
        base = schemes[profile["baseScheme"]]
        for book, ch_map in sorted(profile.get("maxVerseOverrides", {}).items()):
            base_book = base.get(book)
            if not base_book:
                continue
            for ch_str, obs in sorted(ch_map.items(), key=lambda kv: int(kv[0])):
                ch = int(ch_str)
                if ch < 1 or ch > len(base_book):
                    continue
                if only_chapters and (book, ch) not in only_chapters:
                    continue
                bmax = base_book[ch - 1]
                if 0 < obs < bmax:
                    candidates.append(
                        {
                            "path": path,
                            "profileId": pid,
                            "yvpId": yvp_id,
                            "abbr": profile["abbreviation"],
                            "baseScheme": profile["baseScheme"],
                            "book": book,
                            "chapter": ch,
                            "indexMax": obs,
                            "baseMax": bmax,
                        }
                    )
    return candidates


def parse_chapter_filter(raw: list[str] | None) -> set[tuple[str, int]] | None:
    if not raw:
        return None
    out: set[tuple[str, int]] = set()
    for item in raw:
        parts = re.split(r"[:.]", item.strip().upper())
        if len(parts) != 2 or not parts[1].isdigit():
            raise ValueError(f"Invalid chapter spec {item!r}; expected BOOK:CH (e.g. GEN:36)")
        out.add((parts[0], int(parts[1])))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-dir", type=Path, default=REPO_ROOT / "registry/profiles")
    parser.add_argument("--schemes-dir", type=Path, default=REPO_ROOT / "data/compiled/schemes")
    parser.add_argument("--profiles", nargs="*", help="Limit to specific profile IDs (e.g. yvp-75-htb)")
    parser.add_argument("--chapters", nargs="*", help="Limit to specific BOOK:CH pairs (e.g. GEN:36)")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent HTTP workers (default: 4)")
    parser.add_argument("--apply", action="store_true", help="Write verified bridges and override cleanups to profile JSON files")
    parser.add_argument("--audit-out", type=Path, help="Optional Markdown audit output path")
    args = parser.parse_args(argv)

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write("Error: YVP_APP_KEY environment variable is required.\n")
        return 1

    schemes = {
        p.stem: json.loads(p.read_text(encoding="utf-8"))["maxVerses"]
        for p in sorted(args.schemes_dir.glob("*.json"))
    }
    only_profiles = set(args.profiles) if args.profiles else None
    only_chapters = parse_chapter_filter(args.chapters)
    candidates = find_candidates(args.profiles_dir, schemes, only_profiles, only_chapters)
    print(f"Probing {len(candidates)} shorter-than-base chapters with {args.workers} workers...")

    def probe_one(item: dict[str, Any]) -> dict[str, Any]:
        try:
            html = fetch_chapter_html(item["yvpId"], item["book"], item["chapter"], app_key)
            analysis = analyze_chapter_html(html, item["book"], item["chapter"], item["indexMax"], item["baseMax"])
            return {**item, "status": "ok", **analysis}
        except urllib.error.HTTPError as exc:
            return {**item, "status": f"http_{exc.code}", "observedMax": 0, "bridges": [], "contiguous": False, "clearsTruncation": False}
        except Exception as exc:
            return {**item, "status": f"error:{type(exc).__name__}", "observedMax": 0, "bridges": [], "contiguous": False, "clearsTruncation": False}

    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        for res in pool.map(probe_one, candidates):
            results.append(res)

    cleared = [r for r in results if r["clearsTruncation"]]
    with_bridges = [r for r in results if r["bridges"]]
    errors = [r for r in results if r["status"] != "ok"]
    print(
        f"Done: {len(results)} probed | {len(cleared)} terminal-bridge truncations cleared | "
        f"{len(with_bridges)} chapters with bridges | {len(errors)} HTTP/fetch errors"
    )

    profiles_updated = 0
    total_bridges_added = 0
    total_overrides_cleared = 0

    if args.apply:
        by_profile: dict[Path, list[dict[str, Any]]] = {}
        for r in results:
            if r["status"] == "ok" and (r["clearsTruncation"] or r["bridges"]):
                by_profile.setdefault(r["path"], []).append(r)

        for path, rows in sorted(by_profile.items()):
            profile = json.loads(path.read_text(encoding="utf-8"))
            orig_bridges = set(profile.get("bridges", []))
            new_bridges = set(orig_bridges)
            overrides = profile.get("maxVerseOverrides", {})
            cleared_here = 0
            for r in rows:
                if r["clearsTruncation"]:
                    book_map = overrides.get(r["book"], {})
                    if str(r["chapter"]) in book_map:
                        del book_map[str(r["chapter"])]
                        cleared_here += 1
                    if not book_map and r["book"] in overrides:
                        del overrides[r["book"]]
                    new_bridges.update(r["bridges"])
                elif r["bridges"]:
                    # Only record in-chapter bridges that stay within observed bounds
                    new_bridges.update(r["bridges"])

            added_here = len(new_bridges) - len(orig_bridges)
            if cleared_here or added_here:
                profile["bridges"] = sorted(new_bridges)
                profile["maxVerseOverrides"] = overrides
                if cleared_here:
                    mv = reconstruct_profile_max_verses(profile, schemes[profile["baseScheme"]])
                    profile["fingerprint"] = compute_fingerprint(mv)
                path.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                profiles_updated += 1
                total_bridges_added += added_here
                total_overrides_cleared += cleared_here

        print(
            f"Applied updates to {profiles_updated} profiles: "
            f"+{total_bridges_added} bridges, -{total_overrides_cleared} stale chapter overrides."
        )

    if args.audit_out:
        lines = [
            "# YouVersion Platform terminal verse-bridge sweep",
            "",
            f"Probed **{len(results)}** shorter-than-base chapters via live HTML structural markers (`<span class=\"yv-v\" v=\"...\" ev=\"...\">`, zero Scripture text persisted).",
            "",
            f"- **Terminal-bridge truncations cleared:** {len(cleared)} chapters across {len({r['profileId'] for r in cleared})} profiles",
            f"- **Chapters with printed bridges detected:** {len(with_bridges)}",
            f"- **Profiles updated:** {profiles_updated} (+{total_bridges_added} bridges, -{total_overrides_cleared} stale overrides)",
            f"- **Fetch errors (403/404/other):** {len(errors)}",
            "",
            "## Cleared terminal-bridge chapters (sample)",
            "",
            "| Profile | Chapter | Index max | Base max | Detected bridges |",
            "|---|---|---:|---:|---|",
        ]
        for r in sorted(cleared, key=lambda x: (x["book"], x["chapter"], x["profileId"]))[:60]:
            b_preview = ", ".join(r["bridges"][:5]) + (" ..." if len(r["bridges"]) > 5 else "")
            lines.append(f"| `{r['profileId']}` | {r['book']} {r['chapter']} | {r['indexMax']} | {r['baseMax']} | {b_preview} |")
        args.audit_out.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"Wrote audit to {args.audit_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
