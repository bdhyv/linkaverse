#!/usr/bin/env python3
"""Live HTML-marker verification for high-frequency NT boundary overrides across YVP profiles.

Inspects ONLY <span class="yv-v" ...> structural markers in memory (all Scripture
text is discarded immediately and never written to disk) to distinguish:
  1. True versification shifts (e.g., REV 12=17 with plain v="17", 3JN 1=14 with
     plain v="14", 2CO 13=13 with plain v="13", or rsc ROM 14=23 / ROM 16=27), vs.
  2. Terminal USFM verse bridges (<span class="yv-v" ev="18" v="17"> for REV 12:17-18,
     ev="13" v="12" for 1CO 5:12-13, ev="14" v="13" for 2CO 13:13-14,
     ev="15" v="14" for 3JN 1:14-15, ev="14" v="12" for ZEC 12:12-14).

Requires YVP_APP_KEY in the environment. Zero external dependencies.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
import importlib.util
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.youversion.com"
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools/yvp"))

from bridge_bounds import normalize_profile, scheme_maxima

SPAN_V_TAG_RE = re.compile(r'<span\b[^>]*\bclass="yv-v"[^>]*>')
ATTR_V_RE = re.compile(r'\bv="([^"]+)"')
ATTR_EV_RE = re.compile(r'\bev="([^"]+)"')


def parse_chapter_spans(html: str) -> list[tuple[str, str | None]]:
    """Return ordered list of (v, ev_or_none) marker pairs from chapter HTML."""
    out: list[tuple[str, str | None]] = []
    for tag in SPAN_V_TAG_RE.findall(html):
        mv = ATTR_V_RE.search(tag)
        if not mv:
            continue
        v = mv.group(1).strip()
        mev = ATTR_EV_RE.search(tag)
        ev = mev.group(1).strip() if mev else None
        out.append((v, ev))
    return out


def fetch_chapter_spans(bible_id: int, book: str, chapter: int, app_key: str) -> list[tuple[str, str | None]]:
    req = urllib.request.Request(
        f"{API_BASE}/v1/bibles/{bible_id}/passages/{book}.{chapter}?format=html",
        headers={
            "X-YVP-App-Key": app_key,
            "Accept": "application/json",
            "User-Agent": "linkaverse-nt-verifier/0.1",
        },
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            html = payload.get("content", "")
            return parse_chapter_spans(html)
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 3:
                retry = int(exc.headers.get("Retry-After", "5"))
                time.sleep(min(retry, 30))
                continue
            raise
    return []


def _upsert_override(overrides: list[dict[str, Any]], rule: dict[str, Any]) -> bool:
    key = (rule["source"], rule["target"])
    for existing in overrides:
        if (existing.get("source"), existing.get("target")) == key:
            return False
    overrides.append(rule)
    return True


def _add_bridge(bridges: list[str], span: str) -> bool:
    if span not in bridges:
        bridges.append(span)
        bridges.sort()
        return True
    return False


def _find_terminal_bridge(spans: list[tuple[str, str | None]], start_v: int, end_v: int) -> bool:
    for v, ev in spans:
        if v == str(start_v) and ev == str(end_v):
            return True
        if v == f"{start_v}-{end_v}":
            return True
    return False


def _has_plain_verse(spans: list[tuple[str, str | None]], verse: int) -> bool:
    return any(v == str(verse) and ev is None for v, ev in spans)


def verify_profile(path: Path, app_key: str, dry_run: bool) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    bid = data.get("externalIds", {}).get("youversion")
    if bid is None:
        return {"id": data.get("id"), "status": "no_yvp_id", "actions": []}

    base = data.get("baseScheme")
    mvo = data.get("maxVerseOverrides", {})
    bridges: list[str] = list(data.get("bridges", []))
    overrides: list[dict[str, Any]] = list(data.get("mappingOverrides", []))
    actions: list[str] = []
    changed = False

    # 1. eng baseScheme: REV 12=17
    if base == "eng" and mvo.get("REV", {}).get("12") == 17:
        try:
            spans = fetch_chapter_spans(int(bid), "REV", 12, app_key)
            if _find_terminal_bridge(spans, 17, 18):
                if _add_bridge(bridges, "REV 12:17-18"):
                    changed = True
                actions.append("bridge:REV 12:17-18")
            elif spans and _has_plain_verse(spans, 17) and not _has_plain_verse(spans, 18):
                rule = {
                    "source": "REV 13:1",
                    "target": "REV 12:18-13:1",
                    "kind": "merge",
                    "note": "Live HTML-marker verified: REV 12 ends at plain v=17 (no 17-18 bridge); org REV 12:18 opens REV 13:1.",
                }
                if _upsert_override(overrides, rule):
                    changed = True
                actions.append("override:REV 13:1->12:18-13:1")
            else:
                actions.append("ambiguous:REV 12")
        except Exception as exc:
            actions.append(f"err:REV 12:{type(exc).__name__}")

    # 2. eng baseScheme: 3JN 1=14
    if base == "eng" and mvo.get("3JN", {}).get("1") == 14:
        try:
            spans = fetch_chapter_spans(int(bid), "3JN", 1, app_key)
            if _find_terminal_bridge(spans, 14, 15):
                if _add_bridge(bridges, "3JN 1:14-15"):
                    changed = True
                actions.append("bridge:3JN 1:14-15")
            elif spans and _has_plain_verse(spans, 14) and not _has_plain_verse(spans, 15):
                rule = {
                    "source": "3JN 1:14",
                    "target": "3JN 1:14-15",
                    "kind": "merge",
                    "note": "Live HTML-marker verified: 3JN 1 ends at plain v=14 (no 14-15 bridge); merges eng/org 3JN 1:14-15.",
                }
                if _upsert_override(overrides, rule):
                    changed = True
                actions.append("override:3JN 1:14->1:14-15")
            else:
                actions.append("ambiguous:3JN 1")
        except Exception as exc:
            actions.append(f"err:3JN 1:{type(exc).__name__}")

    # 3. eng baseScheme: 2CO 13=13
    if base == "eng" and mvo.get("2CO", {}).get("13") == 13:
        try:
            spans = fetch_chapter_spans(int(bid), "2CO", 13, app_key)
            if _find_terminal_bridge(spans, 13, 14):
                if _add_bridge(bridges, "2CO 13:13-14"):
                    changed = True
                actions.append("bridge:2CO 13:13-14")
            elif spans and _has_plain_verse(spans, 13) and not _has_plain_verse(spans, 14):
                r1 = {
                    "source": "2CO 13:12",
                    "target": "2CO 13:12-13",
                    "kind": "merge",
                    "note": "Live HTML-marker verified: 2CO 13 ends at plain v=13 (org 13-verse numbering); 13:12 combines eng 13:12-13.",
                }
                r2 = {
                    "source": "2CO 13:13",
                    "target": "2CO 13:14",
                    "kind": "renumber",
                    "note": "Live HTML-marker verified: 2CO 13 ends at plain v=13 (org 13-verse numbering); 13:13 maps to eng 13:14 (= org 13:13).",
                }
                c1 = _upsert_override(overrides, r1)
                c2 = _upsert_override(overrides, r2)
                if c1 or c2:
                    changed = True
                actions.append("override:2CO 13=13(org)")
            else:
                actions.append("ambiguous:2CO 13")
        except Exception as exc:
            actions.append(f"err:2CO 13:{type(exc).__name__}")

    # 4. eng or rsc baseScheme: 1CO 5=12 (very frequent terminal bridge 1CO 5:12-13)
    if base in {"eng", "rsc"} and mvo.get("1CO", {}).get("5") == 12:
        try:
            spans = fetch_chapter_spans(int(bid), "1CO", 5, app_key)
            if _find_terminal_bridge(spans, 12, 13):
                if _add_bridge(bridges, "1CO 5:12-13"):
                    changed = True
                actions.append("bridge:1CO 5:12-13")
            else:
                actions.append("non_bridge:1CO 5=12")
        except Exception as exc:
            actions.append(f"err:1CO 5:{type(exc).__name__}")

    # 5. rsc baseScheme: ROM 14=23 and ROM 16=27 (doxology placed at ROM 16:25-27 instead of rsc ROM 14:24-26)
    if base == "rsc" and mvo.get("ROM", {}).get("14") == 23 and mvo.get("ROM", {}).get("16") == 27:
        try:
            s14 = fetch_chapter_spans(int(bid), "ROM", 14, app_key)
            s16 = fetch_chapter_spans(int(bid), "ROM", 16, app_key)
            if (
                _has_plain_verse(s14, 23)
                and not _has_plain_verse(s14, 24)
                and all(_has_plain_verse(s16, v) for v in (25, 26, 27))
            ):
                rule = {
                    "source": "ROM 16:25-27",
                    "target": "ROM 14:24-26",
                    "kind": "parallel_range",
                    "note": "Live HTML-marker verified: ROM 14 ends at v=23 and ROM 16 has vv. 25-27 (doxology at ROM 16:25-27 vs rsc ROM 14:24-26).",
                }
                if _upsert_override(overrides, rule):
                    changed = True
                actions.append("override:rsc ROM 16:25-27->14:24-26")
            if _find_terminal_bridge(s16, 23, 24):
                if _add_bridge(bridges, "ROM 16:23-24"):
                    changed = True
                actions.append("bridge:ROM 16:23-24")
        except Exception as exc:
            actions.append(f"err:ROM 14/16:{type(exc).__name__}")

    # 6. rsc baseScheme: ZEC 12=12 (check for 12-14 bridge)
    if base == "rsc" and mvo.get("ZEC", {}).get("12") == 12:
        try:
            spans = fetch_chapter_spans(int(bid), "ZEC", 12, app_key)
            if _find_terminal_bridge(spans, 12, 14):
                if _add_bridge(bridges, "ZEC 12:12-14"):
                    changed = True
                actions.append("bridge:ZEC 12:12-14")
        except Exception as exc:
            actions.append(f"err:ZEC 12:{type(exc).__name__}")

    data["bridges"] = sorted(set(bridges))
    for (book, ch), end in normalize_profile(data, scheme_maxima(base)).items():
        actions.append(f"terminal-bound:{book} {ch}={end}")
        changed = True
    if changed and not dry_run:
        data["mappingOverrides"] = sorted(
            overrides, key=lambda r: (r["source"], r["target"], r["kind"])
        )
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {"id": data["id"], "yvpId": bid, "changed": changed, "actions": actions}


def _needs_check(path: Path) -> bool:
    data = json.loads(path.read_text(encoding="utf-8"))
    base = data.get("baseScheme")
    mvo = data.get("maxVerseOverrides", {})
    if base == "eng":
        return (
            mvo.get("REV", {}).get("12") == 17
            or mvo.get("3JN", {}).get("1") == 14
            or mvo.get("2CO", {}).get("13") == 13
            or mvo.get("1CO", {}).get("5") == 12
        )
    if base == "rsc":
        return (
            mvo.get("1CO", {}).get("5") == 12
            or mvo.get("ZEC", {}).get("12") == 12
            or (mvo.get("ROM", {}).get("14") == 23 and mvo.get("ROM", {}).get("16") == 27)
        )
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--report-out", type=Path, default=None)
    args = parser.parse_args(argv)

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write("Error: set YVP_APP_KEY in your environment.\n")
        return 1

    profiles_dir = REPO_ROOT / "registry/profiles"
    candidates = [p for p in sorted(profiles_dir.glob("yvp-*.json")) if _needs_check(p)]
    print(f"Found {len(candidates)} YVP profiles with target NT/rsc boundary overrides.")

    results: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = [pool.submit(verify_profile, p, app_key, args.dry_run) for p in candidates]
        for fut in as_completed(futs):
            results.append(fut.result())

    counts: dict[str, int] = {}
    changed_count = 0
    for r in results:
        if r.get("changed"):
            changed_count += 1
        for act in r.get("actions", []):
            counts[act] = counts.get(act, 0) + 1

    print(f"Verified {len(results)} profiles; updated {changed_count} profile files.")
    for act, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        print(f"  {act}: {n}")

    if args.report_out:
        lines = [
            "# YouVersion Platform live NT boundary marker verification",
            "",
            f"Generated on {dt.date.today().isoformat()} by `tools/yvp/verify_nt_boundaries.py`.",
            "",
            "This sweep inspects only `<span class=\"yv-v\" ...>` HTML markers in memory (discarding all Scripture text immediately) across every extracted YouVersion Platform profile whose `maxVerseOverrides` flag high-frequency NT/Russian boundary chapters (`REV 12=17`, `3JN 1=14`, `2CO 13=13`, `1CO 5=12`, and `rsc` `ROM 14=23`/`ROM 16=27`/`ZEC 12=12`).",
            "",
            "Separating explicit USFM verse bridges (`<span class=\"yv-v\" ev=\"...\" v=\"...\">`) from true versification shifts prevents false propagation across clusters that share a chapter-maximum count for different reasons.",
            "",
            "## Summary",
            "",
            f"- Candidate profiles inspected: **{len(results)}**",
            f"- Profiles updated with verified bridges or overrides: **{changed_count}**",
            "",
            "| Finding | Profiles |",
            "|---|---:|",
        ]
        for act, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"| `{act}` | {n} |")
        lines.append("")
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text("\n".join(lines), encoding="utf-8")
        print(f"Wrote audit report: {args.report_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
