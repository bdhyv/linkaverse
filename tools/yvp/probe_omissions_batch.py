#!/usr/bin/env python3
"""Live HTML-marker critical-text omission and bridge probe across YVP full Bibles.

Inspects ONLY <span class="yv-v"> and <span class="yv-vlbl"> markers in memory
across the 16 NT chapters containing the 17 classic critical-text verses
(MAT 12:47 through ROM 16:24). All Scripture text is discarded immediately and
never persisted.

Conservative verification rules:
  - Expands bridged spans (<span class="yv-v" ev="38" v="36">) so verses covered
    by a bridge are never falsely marked omitted.
  - Records a textual_variant omission only when:
      (a) the verse label is explicitly bracketed (e.g., [11] -> inFootnote=true), OR
      (b) the verse is absent from covered spans AND both adjacent verses (v-1 and
          v+1) are present in the chapter markup.
  - Never overwrites existing curated omissions on a profile.

Requires YVP_APP_KEY in the environment. Zero external dependencies.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.youversion.com"
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools/yvp"))

from bridge_bounds import normalize_profile, scheme_maxima

CRITICAL_TEXT_VERSES: dict[tuple[str, int], list[int]] = {
    ("MAT", 12): [47],
    ("MAT", 17): [21],
    ("MAT", 18): [11],
    ("MAT", 23): [14],
    ("MRK", 7): [16],
    ("MRK", 9): [44, 46],
    ("MRK", 11): [26],
    ("MRK", 15): [28],
    ("LUK", 17): [36],
    ("LUK", 23): [17],
    ("JHN", 5): [4],
    ("ACT", 8): [37],
    ("ACT", 15): [34],
    ("ACT", 24): [7],
    ("ACT", 28): [29],
    ("ROM", 16): [24],
}

SPAN_V_TAG_RE = re.compile(r'<span\b[^>]*\bclass="yv-v"[^>]*>')
ATTR_V_RE = re.compile(r'\bv="([^"]+)"')
ATTR_EV_RE = re.compile(r'\bev="([^"]+)"')
SPAN_VLBL_RE = re.compile(r'<span\s+class="yv-vlbl">([^<]+)</span>')


def parse_chapter_markers(html: str) -> tuple[set[int], set[int], list[str]]:
    """Return (covered_verses, bracketed_verses, bridges) with zero text retained."""
    covered: set[int] = set()
    bridges: list[str] = []
    for tag in SPAN_V_TAG_RE.findall(html):
        mv = ATTR_V_RE.search(tag)
        if not mv:
            continue
        v_raw = mv.group(1).strip()
        mev = ATTR_EV_RE.search(tag)
        if mev:
            ev_raw = mev.group(1).strip()
            if v_raw.isdigit() and ev_raw.isdigit():
                start, end = int(v_raw), int(ev_raw)
                if end > start:
                    br = f"{start}-{end}"
                    if br not in bridges:
                        bridges.append(br)
                    covered.update(range(start, end + 1))
                    continue
        if "-" in v_raw:
            parts = v_raw.split("-", 1)
            if parts[0].isdigit() and parts[1].isdigit():
                start, end = int(parts[0]), int(parts[1])
                if end > start:
                    br = f"{start}-{end}"
                    if br not in bridges:
                        bridges.append(br)
                    covered.update(range(start, end + 1))
                    continue
        if v_raw.isdigit():
            covered.add(int(v_raw))

    bracketed = {
        int(lbl.strip("[]"))
        for lbl in SPAN_VLBL_RE.findall(html)
        if lbl.startswith("[") and lbl.endswith("]") and lbl.strip("[]").isdigit()
    }
    return covered, bracketed, bridges


def fetch_html(bible_id: int, book: str, chapter: int, app_key: str) -> str | None:
    req = urllib.request.Request(
        f"{API_BASE}/v1/bibles/{bible_id}/passages/{book}.{chapter}?format=html",
        headers={
            "X-YVP-App-Key": app_key,
            "Accept": "application/json",
            "User-Agent": "linkaverse-omission-probe/0.1",
        },
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                return json.loads(resp.read().decode("utf-8")).get("content", "")
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt < 3:
                time.sleep(min(int(exc.headers.get("Retry-After", "5")), 30))
                continue
            return None
        except Exception:
            if attempt < 2:
                time.sleep(1.0)
                continue
            return None
    return None


def is_full_bible(profile: dict[str, Any]) -> bool:
    ct = profile.get("canon", {}).get("type")
    if ct in {"protestant_66", "catholic_73", "orthodox", "ethiopian"}:
        return True
    books = set(profile.get("canon", {}).get("books", []))
    return len(books) >= 60 and {"MAT", "MRK", "LUK", "JHN", "ACT", "ROM"}.issubset(books)


def has_nt_critical_books(profile: dict[str, Any]) -> bool:
    ct = profile.get("canon", {}).get("type")
    if ct in {"protestant_66", "catholic_73", "orthodox", "ethiopian", "nt_only"}:
        return True
    books = set(profile.get("canon", {}).get("books", []))
    return bool(books & {"MAT", "MRK", "LUK", "JHN", "ACT", "ROM"})


def probe_profile(path: Path, app_key: str, dry_run: bool) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    bid = data.get("externalIds", {}).get("youversion")
    if bid is None:
        return {"id": data["id"], "omissions": 0, "bridges_added": 0, "changed": False}

    existing_omissions: dict[str, dict[str, Any]] = {
        o["ref"]: o for o in data.get("omissions", [])
    }
    bridges: set[str] = set(data.get("bridges", []))
    added_omissions = 0
    added_bridges = 0
    chapters_probed = 0

    canon_books = set(data.get("canon", {}).get("books", []))
    canon_type = data.get("canon", {}).get("type")
    restrict_books = canon_type == "custom" and bool(canon_books)

    for (book, ch), suspect_verses in sorted(CRITICAL_TEXT_VERSES.items()):
        if restrict_books and book not in canon_books:
            continue
        html = fetch_html(int(bid), book, ch, app_key)
        if not html:
            continue
        chapters_probed += 1
        covered, bracketed, ch_bridges = parse_chapter_markers(html)
        for br_span in ch_bridges:
            full_br = f"{book} {ch}:{br_span}"
            if full_br not in bridges:
                bridges.add(full_br)
                added_bridges += 1

        for v in suspect_verses:
            ref = f"{book} {ch}:{v}"
            if ref in existing_omissions:
                continue
            in_footnote = v in bracketed
            adjacent_present = (v - 1) in covered and (v + 1) in covered
            if in_footnote or (v not in covered and adjacent_present):
                existing_omissions[ref] = {
                    "ref": ref,
                    "reason": "textual_variant",
                    "inFootnote": in_footnote,
                    "fallbackAnchor": f"{book} {ch}:{v - 1}-{v + 1}",
                    "note": (
                        "Live HTML-marker verified: verse label bracketed in chapter markup."
                        if in_footnote
                        else "Live HTML-marker verified: verse absent between present adjacent verse markers."
                    ),
                }
                added_omissions += 1

    data["bridges"] = sorted(bridges)
    extended = normalize_profile(data, scheme_maxima(data["baseScheme"]))
    changed = added_omissions > 0 or added_bridges > 0 or bool(extended)
    if changed and not dry_run:
        data["omissions"] = sorted(
            existing_omissions.values(), key=lambda o: o["ref"]
        )
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "id": data["id"],
        "yvpId": bid,
        "abbreviation": data.get("abbreviation"),
        "language": data.get("language"),
        "chaptersProbed": chapters_probed,
        "totalOmissions": len(existing_omissions),
        "addedOmissions": added_omissions,
        "addedBridges": added_bridges,
        "extendedChapters": len(extended),
        "changed": changed,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument(
        "--scope",
        choices=("full", "nt-remaining", "all-nt"),
        default="full",
        help="Which YVP profiles to probe: full Bibles, non-full NT profiles, or all NT-bearing profiles.",
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--report-out", type=Path, default=None)
    args = parser.parse_args(argv)

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write("Error: set YVP_APP_KEY in your environment.\n")
        return 1

    profiles_dir = REPO_ROOT / "registry/profiles"
    candidates: list[Path] = []
    for p in sorted(profiles_dir.glob("yvp-*.json")):
        prof = json.loads(p.read_text(encoding="utf-8"))
        if args.scope == "full":
            if is_full_bible(prof):
                candidates.append(p)
        elif args.scope == "nt-remaining":
            if has_nt_critical_books(prof) and not is_full_bible(prof):
                candidates.append(p)
        else:
            if has_nt_critical_books(prof):
                candidates.append(p)

    print(
        f"Probing critical-text NT omission & bridge markers on {len(candidates)} "
        f"YVP profiles (scope={args.scope}, workers={args.workers})...",
        flush=True,
    )

    results: list[dict[str, Any]] = []
    done = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        futs = [pool.submit(probe_profile, p, app_key, args.dry_run) for p in candidates]
        for fut in as_completed(futs):
            results.append(fut.result())
            done += 1
            if done % 100 == 0 or done == len(candidates):
                om_so_far = sum(r["addedOmissions"] for r in results)
                br_so_far = sum(r["addedBridges"] for r in results)
                print(
                    f"  progress {done}/{len(candidates)} "
                    f"(+{om_so_far} omissions, +{br_so_far} bridges)",
                    flush=True,
                )

    results.sort(key=lambda r: (-r["totalOmissions"], r["id"]))
    with_om = [r for r in results if r["totalOmissions"] > 0]
    changed = [r for r in results if r["changed"]]
    total_added_om = sum(r["addedOmissions"] for r in results)
    total_added_br = sum(r["addedBridges"] for r in results)

    print(
        f"Done: probed={len(results)}, changed={len(changed)}, "
        f"profiles_with_omissions={len(with_om)}, added_omissions={total_added_om}, added_bridges={total_added_br}"
    )

    if args.report_out:
        title_scope = {
            "full": "full-Bible",
            "nt-remaining": "NT-only and partial-NT",
            "all-nt": "all NT-bearing",
        }[args.scope]
        lines = [
            f"# YouVersion Platform {title_scope} critical-text omission and bridge probe",
            "",
            f"Generated on {dt.date.today().isoformat()} by `tools/yvp/probe_omissions_batch.py --scope {args.scope}`.",
            "",
            "Inspected ONLY `<span class=\"yv-v\">` and `<span class=\"yv-vlbl\">` structural markers in memory across the 15 NT chapters containing the 16 classic critical-text verses (`MAT 17:21` through `ROM 16:24`). Zero Scripture text was stored.",
            "",
            "## Summary",
            "",
            f"- YVP profiles probed (`{args.scope}`): **{len(results)}**",
            f"- Profiles updated: **{len(changed)}**",
            f"- Profiles with 1+ verified critical-text omissions: **{len(with_om)}**",
            f"- Total newly verified omission records added: **{total_added_om}**",
            f"- Total newly verified in-chapter NT verse bridges added: **{total_added_br}**",
            "",
            "## Profiles with verified critical-text omissions (top 40)",
            "",
            "| Profile | YVP ID | Abbr | Lang | Omissions | Added bridges |",
            "|---|---:|---|---|---:|---:|",
        ]
        for r in with_om[:40]:
            lines.append(
                f"| `{r['id']}` | {r['yvpId']} | `{r['abbreviation']}` | `{r['language']}` | {r['totalOmissions']} | {r['addedBridges']} |"
            )
        lines.append("")
        args.report_out.parent.mkdir(parents=True, exist_ok=True)
        args.report_out.write_text("\n".join(lines), encoding="utf-8")
        print(f"Wrote audit report: {args.report_out}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
