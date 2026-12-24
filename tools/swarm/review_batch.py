#!/usr/bin/env python3
"""Rehearse a review plan offline, or fetch and check a bounded set of private pairs.

Only --fetch contacts the Platform. This tool never runs workers or approves reviews.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/swarm"))

import chapter_pilot
import prefilter
from adjudicate import load_response
from review_plan import Campaign, MAX_FETCH, schedule
from fetch_chapter_pair import fetch_chapters
from passage_markers import extract_verse_blocks
from witness_packets import cache_path, write_packet


def select(campaign, manifest):
    """Rebuild every selected record before allowing any network or file output."""
    requested = manifest.get("items") if isinstance(manifest, dict) else None
    if not isinstance(requested, list) or not requested:
        raise ValueError("Expected a nonempty candidate list")
    if "schedule" in manifest:
        meta = manifest["schedule"]
        if not isinstance(meta, dict) or not isinstance(meta.get("shard"), list):
            raise ValueError("Invalid batch schedule")
        current = schedule(campaign, meta.get("number"), size=meta.get("size"),
                           profile=meta.get("profile"), shard=tuple(meta["shard"]), expected=meta.get("id"))
        # Compare the entire page, including order, scope, bounds and cost estimates.
        if json.dumps(current, sort_keys=True) != json.dumps(manifest, sort_keys=True):
            raise ValueError("Stale or edited scheduled batch; regenerate the manifest")
        return current["items"]
    current = {i["planId"]: i for i in campaign.items() if i["status"] == "candidate"}
    selected = []
    for item in requested:
        plan_id = item.get("planId") if isinstance(item, dict) else None
        fresh = current.pop(plan_id, None) if isinstance(plan_id, str) else None
        # Canonical JSON also distinguishes integers, booleans and floats.
        if not fresh or json.dumps(fresh, sort_keys=True) != json.dumps(item, sort_keys=True):
            raise ValueError("Stale, repeated, edited or ineligible plan; regenerate the manifest")
        selected.append(fresh)
    return selected


def synthetic_chapter(structure, book, chapter):
    """Render synthetic marker HTML from the edition, independently of printed_markers."""
    prefix = f"{book} {chapter}:"
    omitted = {int(r[len(prefix):]) for r in structure["skippedVerses"] if r.startswith(prefix)}
    bridges = {}
    for ref in structure["bridges"]:
        if ref.startswith(prefix):
            start, end = map(int, ref[len(prefix):].split("-"))
            bridges[start] = end
    parts = []
    verse = 0 if 0 in bridges else 1
    while verse <= structure["maxVerses"][book][chapter - 1]:
        end = bridges.get(verse, verse)
        if end < verse:
            raise ValueError("Invalid synthetic bridge")
        label = f"<span class='yv-vlbl'>[{verse}]</span>" if verse in omitted else "x"
        parts.append(f"<span class='yv-v' ev='{end}' v='{verse}'>{label}</span>")
        verse = end + 1
    return extract_verse_blocks("".join(parts), book, chapter)


def make_pair(item, read_chapter):
    pair = {k: item[k] for k in ("planId", "targetBibleId", "anchorBibleId", "book",
                                 "anchorBook", "anchorChapters")}
    pair["chapters"] = [item["chapter"]]
    pair["targetVerses"] = read_chapter(item["profile"], item["book"], item["chapter"])
    pair["anchorVerses"] = [v for c in item["anchorChapters"]
                            for v in read_chapter(item["anchorProfile"], item["anchorBook"], c)]
    return pair


def prepare_pair(campaign, item, pair):
    if not isinstance(pair, dict) or pair.get("planId") != item["planId"]:
        raise ValueError("Pair belongs to another plan")
    summary, packet = chapter_pilot.prepare(
        pair, campaign.structures[item["profile"]], campaign.schemes[item["baseScheme"]],
        item["book"], item["chapter"], prefilter, context=item,
    )
    if (summary["decision"] != "flagged" or packet["chapterSignature"] != item["chapterSignature"]
            or packet["planId"] != item["planId"]):
        raise ValueError("Pilot did not bind the planned review")
    return summary, packet


def preflight(campaign, item, pair):
    return prepare_pair(campaign, item, pair)[0]


def run(campaign, items, *, mode, directory=None, resume=False):
    if mode not in ("rehearse", "fetch", "check") or (resume and mode != "fetch"):
        raise ValueError("Invalid batch mode")
    if mode == "fetch" and not 1 <= len(items) <= MAX_FETCH:
        raise ValueError(f"Select 1 to {MAX_FETCH} candidate pairs per live batch")
    paths = {}
    if mode != "rehearse":
        for item in items:
            pid = item["planId"]
            path = cache_path(directory / f"{pid}.json")
            if mode == "fetch" and path.exists() and not resume:
                raise ValueError("Pair already exists; inspect it or explicitly --resume this batch")
            paths[pid] = path
    key = os.environ.get("YVP_APP_KEY", "").strip() if mode == "fetch" else None
    if mode == "fetch" and not key:
        raise ValueError("Set YVP_APP_KEY for --fetch")

    stats = {"mode": mode, "pairs": 0, "targetMarkers": 0, "anchorMarkers": 0,
             "chapterRequests": 0, "reusedPairs": 0}
    # Keep shared chapters only within this bounded batch, never in a global cache.
    fetched = {}

    def read_chapter(pid, book, ch):
        if mode == "rehearse":
            return synthetic_chapter(campaign.structures[pid], book, ch)
        coord = pid, book, ch
        if coord not in fetched:
            bid = campaign.profiles[pid]["externalIds"]["youversion"]
            fetched[coord] = fetch_chapters(bid, book, [ch], key)
            stats["chapterRequests"] += 1
        return fetched[coord]

    for item in items:
        path = paths.get(item["planId"])
        reuse = mode == "check" or (resume and path.exists())
        try:
            if reuse:
                pair = load_response(path.read_text(encoding="utf-8"))
                stats["reusedPairs"] += 1
            else:
                pair = make_pair(item, read_chapter)
            summary = preflight(campaign, item, pair)
            if mode == "fetch" and not reuse:
                write_packet(path, pair, create_only=True)
        except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
            # A response or parser error can contain private input. Report only the coordinate.
            reason = f"HTTP {exc.code}" if isinstance(exc, urllib.error.HTTPError) else type(exc).__name__
            if isinstance(exc, urllib.error.HTTPError):
                exc.close()
            raise ValueError(f"{item['profile']} {item['book']}.{item['chapter']} failed ({reason}) "
                             f"after {stats['pairs']} complete pairs") from None
        stats["pairs"] += 1
        stats["targetMarkers"] += summary["targetCount"]
        stats["anchorMarkers"] += summary["anchorCount"]
    return stats


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--rehearse", action="store_true", help="Synthetic inputs only; default: all candidates")
    mode.add_argument("--fetch", action="store_true", help=f"Fetch up to {MAX_FETCH} planned private pairs")
    mode.add_argument("--check", action="store_true", help="Revalidate existing pairs offline")
    parser.add_argument("--manifest", type=Path, help="JSON from review_plan.py --list candidate")
    parser.add_argument("--directory", type=Path, default=ROOT / ".cache/swarm/planned")
    parser.add_argument("--resume", action="store_true", help="Reuse existing pairs only after validation")
    args = parser.parse_args(argv)
    if args.resume and not args.fetch:
        parser.error("--resume requires --fetch")
    if not args.rehearse and not args.manifest:
        parser.error("Select a candidate --manifest for --fetch or --check")
    try:
        campaign = Campaign.load()
        if args.manifest:
            items = select(campaign, load_response(args.manifest.read_text(encoding="utf-8")))
        else:
            items = (i for i in campaign.items() if i["status"] == "candidate")
        result = run(campaign, items, mode="fetch" if args.fetch else "check" if args.check else "rehearse",
                     directory=args.directory, resume=args.resume)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Batch failed: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
