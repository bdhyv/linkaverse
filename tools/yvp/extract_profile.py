#!/usr/bin/env python3
"""Extract a copyright-free structural TranslationProfile from a YouVersion Platform Bible.

1. Fetches /v1/bibles/{id}/index (1 API call, zero Scripture text).
2. Computes exact chapter maxVerses and SHA-256 structural fingerprint.
3. Scores the structure against all compiled canonical schemes to choose baseScheme
   and compute maxVerseOverrides.
4. Optionally probes diagnostic chapters (/v1/bibles/{id}/passages/{BOOK}.{CH})
   to detect omitted verses (e.g., [11] in NIV MAT 18) and bridged verses (v="1-2"),
   discarding all Scripture text immediately.
5. Emits:
   - A new profile in registry/profiles/ or a refresh draft in .cache/yvp/drafts/.
   - A local swarm task packet under .cache/swarm/tasks/ listing flagged chapters
     for dual-agent verse-block comparison.

Requires YVP_APP_KEY in the environment. Zero external dependencies.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.youversion.com"
REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools/yvp"))
sys.path.insert(0, str(REPO_ROOT / "tools"))

from bridge_bounds import terminal_extensions
from profile_counts import chapter_overrides, compute_fingerprint

PROTESTANT_66 = {
    "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT", "1SA", "2SA",
    "1KI", "2KI", "1CH", "2CH", "EZR", "NEH", "EST", "JOB", "PSA", "PRO",
    "ECC", "SNG", "ISA", "JER", "LAM", "EZK", "DAN", "HOS", "JOL", "AMO",
    "OBA", "JON", "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL",
    "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
    "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
    "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
}

NT_27 = {
    "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
    "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
    "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
}

# Chapters containing the 17 classic critical-text NT omissions (16 NA/UBS verses + MAT 12:47).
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


def parse_yv_verse_markers(html: str) -> tuple[set[int], list[str]]:
    """Return (covered_verse_numbers, bridge_specs) from YVP passage HTML.

    Supports single-verse spans (<span class="yv-v" v="12">), ev/v bridged spans
    (<span class="yv-v" ev="13" v="12">), and hyphenated spans (v="12-13").
    Discards all text immediately.
    """
    covered: set[int] = set()
    bridges: list[str] = []
    for tag in SPAN_V_TAG_RE.findall(html):
        m_v = ATTR_V_RE.search(tag)
        if not m_v:
            continue
        v_raw = m_v.group(1).strip()
        m_ev = ATTR_EV_RE.search(tag)
        if m_ev:
            ev_raw = m_ev.group(1).strip()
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
    return covered, bridges


def _load_prefilter():
    spec = importlib.util.spec_from_file_location(
        "prefilter", REPO_ROOT / "tools/swarm/prefilter.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def api_get(path: str, app_key: str) -> dict[str, Any]:
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        headers={
            "X-YVP-App-Key": app_key,
            "Accept": "application/json",
            "User-Agent": "linkaverse-extractor/0.1",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "bible"


def parse_index_structure(index_payload: dict[str, Any]) -> tuple[dict[str, list[int]], list[str]]:
    max_verses: dict[str, list[int]] = {}
    books_order: list[str] = []
    for book in index_payload.get("books", []):
        bid = str(book.get("id", "")).upper()
        if not re.match(r"^[A-Z0-9]{3}$", bid):
            continue
        chapters_map: dict[int, int] = {}
        for ch in book.get("chapters", []):
            cid = str(ch.get("id", ""))
            if not cid.isdigit():
                continue
            ch_num = int(cid)
            if ch_num < 1:
                continue
            v_nums = [
                int(v["id"])
                for v in ch.get("verses", [])
                if str(v.get("id", "")).isdigit()
            ]
            if v_nums:
                chapters_map[ch_num] = max(v_nums)
        if not chapters_map:
            continue
        max_ch = max(chapters_map.keys())
        max_verses[bid] = [chapters_map.get(c, 0) for c in range(1, max_ch + 1)]
        books_order.append(bid)
    return max_verses, books_order


def score_against_schemes(
    max_verses: dict[str, list[int]],
    schemes_dir: Path,
) -> tuple[str, dict[str, Any], dict[str, dict[str, int]]]:
    """Choose the closest compiled canonical scheme by exact chapter-count match."""
    # Prefer eng over org on ties for NT-only editions that match both identically
    preference = ["eng", "org", "lxx", "vul", "rso", "rsc", "ethiopian_custom"]
    best_id = "eng"
    best_scheme: dict[str, Any] = {}
    # A partial edition can score below -1 against every scheme.
    best_score = None

    for sid in preference:
        path = schemes_dir / f"{sid}.json"
        if not path.exists():
            continue
        scheme = json.loads(path.read_text(encoding="utf-8"))
        s_max = scheme.get("maxVerses", {})
        matched = 0
        mismatched = 0
        for book, chaps in max_verses.items():
            sch_chaps = s_max.get(book)
            if not sch_chaps:
                mismatched += len(chaps)
                continue
            for idx, mv in enumerate(chaps):
                smv = sch_chaps[idx] if idx < len(sch_chaps) else None
                if smv == mv:
                    matched += 1
                else:
                    mismatched += 1
        score = (matched - mismatched, -preference.index(sid))
        if best_score is None or score > best_score:
            best_score = score
            best_id = sid
            best_scheme = scheme

    if best_score is None:
        raise ValueError(f"No compiled schemes found in {schemes_dir}")
    return best_id, best_scheme, chapter_overrides(max_verses, best_scheme["maxVerses"])


def probe_critical_text_omissions(
    bible_id: int,
    books_present: set[str],
    app_key: str,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Inspect critical-text NT chapters via HTML markers only (text is discarded)."""
    omissions: list[dict[str, Any]] = []
    bridges: list[str] = []

    for (book, ch), suspect_verses in sorted(CRITICAL_TEXT_VERSES.items()):
        if book not in books_present:
            continue
        try:
            payload = api_get(f"/v1/bibles/{bible_id}/passages/{book}.{ch}?format=html", app_key)
        except urllib.error.HTTPError:
            continue
        html = payload.get("content", "")
        covered_verses, ch_bridges = parse_yv_verse_markers(html)
        vlbls = SPAN_VLBL_RE.findall(html)
        bracketed = {
            int(lbl.strip("[]"))
            for lbl in vlbls
            if lbl.startswith("[") and lbl.endswith("]") and lbl.strip("[]").isdigit()
        }
        for br_span in ch_bridges:
            br = f"{book} {ch}:{br_span}"
            if br not in bridges:
                bridges.append(br)

        for v in suspect_verses:
            in_footnote = v in bracketed
            adjacent_present = (v - 1) in covered_verses and (v + 1) in covered_verses
            if in_footnote or (v not in covered_verses and adjacent_present):
                omissions.append(
                    {
                        "ref": f"{book} {ch}:{v}",
                        "reason": "textual_variant",
                        "inFootnote": in_footnote,
                        "fallbackAnchor": f"{book} {ch}:{v - 1}-{v + 1}",
                        "note": "Detected absent or bracketed in chapter markup during structural probe.",
                    }
                )
    return omissions, sorted(bridges)


def infer_canon(books_order: list[str]) -> dict[str, Any]:
    bset = set(books_order)
    if bset == PROTESTANT_66:
        return {"type": "protestant_66"}
    if bset == NT_27:
        return {"type": "nt_only"}
    return {"type": "custom", "books": books_order}


def output_paths(bible_id: int, profile_id: str, out_profile: Path | None,
                 task_out: Path | None) -> tuple[Path, Path, bool]:
    """Registry imports are create-only, even after an abbreviation changes."""
    registry = (REPO_ROOT / "registry/profiles").resolve()
    existing = next(registry.glob(f"yvp-{bible_id}-*.json"), None)
    directory = REPO_ROOT / ".cache/yvp/drafts" if existing else registry
    out = out_profile or directory / f"{profile_id}.json"
    task_dir = ".cache/yvp/tasks" if existing else ".cache/swarm/tasks"
    task = task_out or REPO_ROOT / task_dir / f"{profile_id}.json"
    if out.is_symlink() or task.is_symlink() or out.resolve() == task.resolve():
        raise ValueError("Profile and task need distinct, non-symlink output files")
    if registry in task.resolve().parents:
        raise ValueError("Cannot write a task packet into the profile registry")
    publish = registry in out.resolve().parents
    if publish and (existing or out.exists() or out.resolve() != registry / f"{profile_id}.json"):
        raise ValueError("Registry profiles are create-only; use --out-profile under .cache/ for a draft")
    return out, task, publish


def write_json(path: Path, data: dict, *, create_only: bool = False) -> None:
    """Publish a complete file; concurrent registry writers cannot clobber each other."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        pending = Path(tmp.name)
    try:
        pending.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        if create_only:
            pending.chmod(0o644)
            os.link(pending, path)
        else:
            pending.replace(path)
    finally:
        pending.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bible-id", type=int, required=True, help="YouVersion Platform Bible ID")
    parser.add_argument(
        "--probe-omissions",
        action="store_true",
        help="Probe the 15 critical-text NT chapters for bracketed/missing verses.",
    )
    parser.add_argument(
        "--out-profile",
        type=Path,
        default=None,
        help="Default: create a new registry profile or refresh a draft in .cache/yvp/drafts/.",
    )
    parser.add_argument(
        "--task-out",
        type=Path,
        default=None,
        help="Optional output path for the local swarm pre-filter packet (.cache/swarm/tasks/...).",
    )
    args = parser.parse_args(argv)

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write("Error: set YVP_APP_KEY in your environment.\n")
        return 1

    # Load metadata from local catalog if present, otherwise fetch /v1/bibles/{id}
    meta: dict[str, Any] = {}
    catalog_path = REPO_ROOT / "data/yvp/catalog.json"
    if catalog_path.exists():
        cat = json.loads(catalog_path.read_text(encoding="utf-8"))
        for row in cat.get("bibles", []):
            if int(row["id"]) == args.bible_id:
                meta = row
                break
    if not meta:
        row = api_get(f"/v1/bibles/{args.bible_id}", app_key)
        meta = {
            "id": int(row["id"]),
            "abbreviation": row.get("abbreviation") or row.get("localized_abbreviation") or f"v{args.bible_id}",
            "title": row.get("title") or row.get("localized_title") or f"Bible {args.bible_id}",
            "languageTag": row.get("language_tag") or "und",
        }

    abbr = meta.get("abbreviation") or f"v{args.bible_id}"
    profile_id = f"yvp-{args.bible_id}-{slugify(abbr)}"
    try:
        out_path, task_path, publish = output_paths(args.bible_id, profile_id, args.out_profile, args.task_out)
    except ValueError as exc:
        sys.stderr.write(f"{exc}\n")
        return 2

    index_payload = api_get(f"/v1/bibles/{args.bible_id}/index", app_key)
    max_verses, books_order = parse_index_structure(index_payload)
    if not books_order:
        sys.stderr.write(
            f"Skipping Bible {args.bible_id} ({meta.get('abbreviation', '')}): /index returned 0 indexed books.\n"
        )
        return 2
    omissions: list[dict[str, Any]] = []
    bridges: list[str] = []
    if args.probe_omissions:
        omissions, bridges = probe_critical_text_omissions(args.bible_id, set(books_order), app_key)
        # The index can stop at v, while the printed unit runs through ev.
        # Score, hash and prefilter the same corrected table, including partial books.
        for (book, ch), end in terminal_extensions(bridges, max_verses).items():
            max_verses[book][ch - 1] = end

    schemes_dir = REPO_ROOT / "data/compiled/schemes"
    base_id, base_scheme, overrides = score_against_schemes(max_verses, schemes_dir)

    profile: dict[str, Any] = {
        "schemaVersion": "1.0.0",
        "id": profile_id,
        "abbreviation": abbr,
        "name": meta.get("title") or abbr,
        "language": meta.get("languageTag") or "und",
        "externalIds": {"youversion": args.bible_id},
        "baseScheme": base_id,
        "canon": infer_canon(books_order),
        "maxVerseOverrides": overrides,
        "omissions": omissions,
        "bridges": bridges,
        "mappingOverrides": [],
        "fingerprint": compute_fingerprint(max_verses),
    }

    # Run deterministic swarm pre-filter and emit local task packet
    pf = _load_prefilter()
    report = pf.prefilter_structure(
        {
            "maxVerses": max_verses,
            "skippedVerses": [o["ref"] for o in omissions],
            "bridges": bridges,
        },
        base_scheme,
    )
    write_json(task_path, {
        "profileId": profile_id,
        "youversionId": args.bible_id,
        "language": profile["language"],
        "baseScheme": base_id,
        "fingerprint": profile["fingerprint"],
        "prefilter": report,
    })
    write_json(out_path, profile, create_only=publish)

    print(
        f"Profile {profile_id}: books={len(books_order)}, baseScheme={base_id}, "
        f"overrides={sum(len(v) for v in overrides.values())}, omissions={len(omissions)}, "
        f"flagged_chapters={report['flaggedCount']}/{report['totalChapters']} ({report['flaggedPercent']}%)"
    )
    print(f"  wrote {'new profile' if publish else 'draft (registry unchanged)'}: {out_path}")
    print(f"  wrote swarm packet: {task_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
