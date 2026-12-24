#!/usr/bin/env python3
"""Plan independent YVP chapter comparisons from local structural metadata only.

Candidates are not verified correspondences or guarantees of Platform access.
No network requests, worker calls or changes to the review ledger.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/swarm"))

import triage
from cluster_fingerprints import _load_validated_profiles
from index_audit import discrepancies, edition_id
import marker_exceptions
from linkaverse.ref import parse_span
from registry_chapter import edition_structure
from witness_packets import checked_verses

MAX_FETCH = 25


def _chapters(ref):
    """Include book- and chapter-wide abstentions as well as verse ranges."""
    if ":" not in ref:
        book, _, chapter = ref.partition(" ")
        yield book, int(chapter) if chapter else None
        return
    span = parse_span(ref)
    for ch in range(span.start_chapter, span.end_chapter + 1):
        yield span.book, ch


def _exceptions(profile):
    """A plain-looking chapter can still receive an inverse mapping from another."""
    refs = list(profile.get("bridges", []))
    refs.extend(o["ref"] for o in profile.get("omissions", []))
    refs.extend(u["ref"] for u in profile.get("unmapped", []))
    for rule in profile.get("mappingOverrides", []):
        refs.extend((rule["source"], rule["target"]))
    return {coord for ref in refs for coord in _chapters(ref)}


def anchor_window(row, base):
    """Use the same chapter and existing mapping destinations, never guessed offsets."""
    book, ch = row["book"], row["chapter"]
    evidence = row["evidence"]
    destinations = {(book, ch)} if evidence["baseMaximum"] else set()
    covered = set()
    for marker in evidence["markers"]:
        if marker[0] != "mapping":
            continue
        destinations.update(_chapters(marker[2]))
        # Where the base has no such chapter, require rules spanning every
        # whole numbered source position before suggesting a different window.
        source = parse_span(marker[1])
        if not source.start_part and not source.end_part and marker[3] != "partial":
            first = source.start_verse if source.start_chapter == ch else 1
            last = source.end_verse if source.end_chapter == ch else evidence["profileMaximum"]
            covered.update(range(first, last + 1))
    if not evidence["baseMaximum"] and not set(range(1, evidence["profileMaximum"] + 1)) <= covered:
        return None
    if len({b for b, _ in destinations}) != 1:
        return None
    anchor_book, first = min(destinations)
    last = max(destinations)[1]
    counts = base["maxVerses"].get(anchor_book, [])
    if not 1 <= first <= last <= len(counts) or not all(counts[first - 1:last]):
        return None
    return anchor_book, tuple(range(first, last + 1))


class Campaign:
    """One consistent snapshot of editions, reviews, disputes and public catalog."""

    def __init__(self, profiles, schemes, catalog, reviews, disputes):
        self.profiles = {p["id"]: p for p in profiles}
        self.schemes = schemes
        self.queue = triage.build_queue(profiles, schemes, reviews, disputes)
        self.drift = discrepancies(profiles, {s: b["maxVerses"] for s, b in schemes.items()})
        self.catalog = {entry["id"]: set(entry["books"]) for entry in catalog}
        self.structures = {}
        self.marker_receipts = {}
        self.excluded = {}
        self.by_scheme = defaultdict(list)
        self.by_language = defaultdict(list)
        for p in sorted(profiles, key=edition_id):
            pid, sid = p["id"], p["baseScheme"]
            self.structures[pid] = edition_structure(p, schemes[sid])
            if pid in self.drift or edition_id(p) not in self.catalog:
                continue
            self.excluded[pid] = _exceptions(p)
            self.by_scheme[sid].append(pid)
            self.by_language[sid, p["language"]].append(pid)
        for pid, book, ch in disputes:
            if pid in self.excluded:
                self.excluded[pid].add((book, ch))

    @classmethod
    def load(cls, root=ROOT):
        profiles = [p for _, p in _load_validated_profiles(root / "registry/profiles")]
        if not profiles:
            raise ValueError("Empty YVP registry")
        schemes = {p.stem: json.loads(p.read_text(encoding="utf-8"))
                   for p in (root / "data/compiled/schemes").glob("*.json")}
        catalog = json.loads((root / "data/yvp/catalog.json").read_text(encoding="utf-8"))
        reviews = json.loads((root / "data/yvp/verified-chapters.json").read_text(encoding="utf-8"))
        campaign = cls(profiles, schemes, catalog["bibles"], triage.review_index(reviews, root),
                       triage.load_disputes(root / "data/disputes"))
        campaign.marker_receipts = marker_exceptions.load(
            root, campaign.profiles, lambda p: campaign.structures[p["id"]]["maxVerses"])
        for pid, receipt in campaign.marker_receipts.items():
            if pid in campaign.excluded:
                campaign.excluded[pid].update(receipt["holds"])
        return campaign

    def _anchor(self, target, book, chapters):
        sid = target["baseScheme"]
        base = self.schemes[sid]["maxVerses"][book]
        # Prefer the source language, then English; break ties by numeric ID.
        groups = (self.by_language[sid, target["language"]], self.by_language[sid, "en"],
                  self.by_scheme[sid])
        for group in groups:
            for pid in group:
                if pid == target["id"] or book not in self.catalog[edition_id(self.profiles[pid])]:
                    continue
                exceptions = self.excluded[pid]
                counts = self.structures[pid]["maxVerses"].get(book, [])
                if (book, None) in exceptions or len(counts) < chapters[-1]:
                    continue
                if all((book, c) not in exceptions and counts[c - 1] == base[c - 1] for c in chapters):
                    return self.profiles[pid]
        return None

    def plan(self, route, pid, row):
        p = self.profiles[pid]
        book, ch = row["book"], row["chapter"]
        bid = edition_id(p)
        item = {
            "profile": pid, "targetBibleId": bid, "book": book, "chapter": ch,
            "chapterSignature": row["chapterSignature"], "baseScheme": p["baseScheme"],
            "profileMaximum": row["evidence"]["profileMaximum"], "baseMaximum": row["evidence"]["baseMaximum"],
            "route": route, "targetMarkerCount": triage.target_marker_count(row),
        }
        if route in ("humanReview", "sourceGap"):
            return {**item, "status": route}
        if pid in self.drift:
            return {**item, "status": "indexDrift"}
        if book not in self.catalog.get(bid, ()):
            return {**item, "status": "outsideCatalog"}
        if pid in self.marker_receipts and (book, ch) in self.marker_receipts[pid]["holds"]:
            return {**item, "status": "manualWindow"}
        base = self.schemes[p["baseScheme"]]
        window = anchor_window(row, base)
        if not window:
            return {**item, "status": "manualWindow"}
        anchor_book, chapters = window
        anchor = self._anchor(p, anchor_book, chapters)
        if not anchor:
            return {**item, "status": "noPlainAnchor"}
        counts = base["maxVerses"][anchor_book]
        item.update(status="candidate", anchorProfile=anchor["id"], anchorBibleId=edition_id(anchor),
                    anchorBook=anchor_book, anchorChapters=list(chapters),
                    anchorMaxima=[counts[c - 1] for c in chapters])
        # Bind both editions and every anchor chapter, not just a total count.
        item["planId"] = triage.signature(item)
        return item

    def items(self, *, profile=None, shard=(1, 1), chapter=None):
        if profile and profile not in self.profiles:
            raise ValueError("Unknown YVP profile")
        for route, pid, row in triage.assignments(self.queue, profile=profile, shard=shard):
            if chapter is None or (row["book"], row["chapter"]) == chapter:
                yield self.plan(route, pid, row)


def check_pair(item, pair):
    """Check a planned window before passing it to the normal target checks."""
    if item["status"] != "candidate":
        raise ValueError("No automatic comparison window for this assignment")
    expected = {k: item[k] for k in ("targetBibleId", "anchorBibleId", "book", "anchorBook", "anchorChapters")}
    expected["chapters"] = [item["chapter"]]
    if (not isinstance(pair, dict)
            or json.dumps([pair.get(k) for k in expected]) != json.dumps(list(expected.values()))
            or pair.get("planId", item["planId"]) != item["planId"]):
        raise ValueError("Pair does not match planned editions and chapter windows")
    book, chapters = item["anchorBook"], item["anchorChapters"]
    anchor = checked_verses(pair["anchorVerses"], book=book, chapters=chapters)
    optional = {f"{book} {c}:0" for c in chapters}
    actual = [r["ref"] for r in anchor if r["ref"] not in optional]
    plain = [f"{book} {c}:{v}" for c, n in zip(chapters, item["anchorMaxima"]) for v in range(1, n + 1)]
    if actual != plain:
        raise ValueError("Anchor markers differ from the selected plain window")


def current_plan(pid, book, chapter, plan_id):
    item = next(Campaign.load().items(profile=pid, chapter=(book, chapter)), None)
    if item is None or item["status"] != "candidate" or item["planId"] != plan_id:
        raise ValueError("Stale or unavailable review plan; regenerate the assignment")
    return item


def report(items, *, status=None, limit=10):
    counts = Counter()
    selected = []
    targets = anchors = 0
    for item in items:
        counts[item["status"]] += 1
        if item["status"] == "candidate":
            targets += item["targetMarkerCount"]
            anchors += sum(item["anchorMaxima"])
        if status in ("all", item["status"]) and (not limit or len(selected) < limit):
            selected.append(item)
    result = {"pending": sum(counts.values()), "byStatus": dict(sorted(counts.items())),
              "candidateTargetMarkers": targets, "candidateAnchorMarkers": anchors}
    if status:
        result["items"] = selected
    return result


def chapter_reads(items):
    """Distinct reads in a cold batch, matching review_batch's in-memory cache."""
    coords = {(i["profile"], i["book"], i["chapter"]) for i in items}
    coords.update((i["anchorProfile"], i["anchorBook"], chapter)
                  for i in items for chapter in i["anchorChapters"])
    return len(coords)


def schedule(campaign, number, *, size=MAX_FETCH, profile=None, shard=(1, 1), expected=None):
    """Page a fixed snapshot. Group identical anchor windows in first-seen order."""
    if type(size) is not int or not 1 <= size <= MAX_FETCH:
        raise ValueError(f"Batch size must be between 1 and {MAX_FETCH}")
    if type(number) is not int or number < 1:
        raise ValueError("Batch number must be a positive integer")
    if profile is not None and (not isinstance(profile, str) or not profile or shard != (1, 1)):
        raise ValueError("Invalid profile or shard scope")
    if (not isinstance(shard, tuple) or len(shard) != 2 or not all(type(n) is int for n in shard)
            or not 1 <= shard[0] <= shard[1]):
        raise ValueError("Invalid schedule shard")

    result = report(campaign.items(profile=profile, shard=shard), status="candidate", limit=0)
    ranked = result.pop("items")
    groups = defaultdict(list)
    for item in ranked:
        groups[item["anchorProfile"], item["anchorBook"], tuple(item["anchorChapters"])].append(item)
    grouped = [item for group in groups.values() for item in group]

    def cost(rows):
        return sum(chapter_reads(rows[i:i + size]) for i in range(0, len(rows), size))

    # A shard or edition may already have optimal locality in triage order.
    baseline, grouped_cost = cost(ranked), cost(grouped)
    ordered = grouped if grouped_cost < baseline else ranked
    scope = {"size": size, "profile": profile, "shard": list(shard)}
    schedule_id = triage.signature({**scope, "planIds": [i["planId"] for i in ordered]})
    if expected is not None and schedule_id != expected:
        raise ValueError("Stale schedule; regenerate the candidate batches")
    count = (len(ordered) + size - 1) // size
    if number > count:
        raise ValueError(f"Batch {number} not available ({count} batches in scope)")
    selected = ordered[(number - 1) * size:number * size]
    result["schedule"] = {
        **scope, "id": schedule_id, "number": number, "count": count,
        "order": "sharedAnchor" if grouped_cost < baseline else "triage",
        "triageChapterReads": baseline, "scheduledChapterReads": min(baseline, grouped_cost),
        "batchChapterReads": chapter_reads(selected),
    }
    result["items"] = selected
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--profile")
    scope.add_argument("--shard", type=triage.shard_spec, default=(1, 1), metavar="I/N")
    parser.add_argument("--chapter", help="Inspect a single pending chapter of --profile, e.g. PSA.123")
    parser.add_argument("--list", choices=("all", "candidate", "humanReview", "sourceGap", "indexDrift",
                                           "outsideCatalog", "manualWindow", "noPlainAnchor"))
    parser.add_argument("--limit", type=int, help="Number of items to display; default 10, 0 shows all")
    parser.add_argument("--batch", type=int, help="Select one numbered candidate batch (1-based)")
    parser.add_argument("--batch-size", type=int, help=f"Maximum pairs per batch (default and limit {MAX_FETCH})")
    parser.add_argument("--expect-schedule", help="Require the same schedule ID when selecting another batch")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative")
    if args.batch is not None and (args.list or args.limit is not None or args.chapter):
        parser.error("--batch selects candidates; do not combine with --list, --limit or --chapter")
    if args.batch is None and (args.batch_size is not None or args.expect_schedule is not None):
        parser.error("--batch-size and --expect-schedule require --batch")
    chapter = None
    if args.chapter is not None:
        if not args.profile or not re.fullmatch(r"[A-Z0-9]{3}\.[1-9][0-9]*", args.chapter):
            parser.error("--chapter needs --profile and a BOOK.NUMBER coordinate")
        book, ch = args.chapter.split(".")
        chapter = book, int(ch)
    try:
        campaign = Campaign.load()
        if args.batch is not None:
            result = schedule(campaign, args.batch, size=MAX_FETCH if args.batch_size is None else args.batch_size,
                              profile=args.profile, shard=args.shard, expected=args.expect_schedule)
        else:
            items = campaign.items(profile=args.profile, shard=args.shard, chapter=chapter)
            result = report(items, status=args.list or ("all" if chapter else None),
                            limit=10 if args.limit is None else args.limit)
        if chapter and not result["pending"]:
            raise ValueError("Not a pending chapter; inspect the registry and review ledger")
    except (OSError, TypeError, ValueError, KeyError, IndexError) as exc:
        parser.exit(1, f"Review planning failed: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
