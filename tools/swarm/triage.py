#!/usr/bin/env python3
"""Rank outstanding YouVersion chapter checks and reviewer disputes. See docs/swarm-verification.md."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "packages/python"))
sys.path.insert(0, str(ROOT / "tools/yvp"))

from cluster_fingerprints import _load_validated_profiles
from linkaverse.ref import expand_span_points, parse_span
from witness_packets import printed_markers

ROUTES = ("paired", "sourceGap", "anchorGap", "humanReview")


def review_index(records, root=ROOT):
    """A duplicate row or missing audit must not silently suppress a review."""
    if not isinstance(records, list):
        raise ValueError("Expected an array of verified chapters")
    reviews = {}
    for i, row in enumerate(records, 1):
        if not isinstance(row, dict) or set(row) != {"profile", "book", "chapter", "chapterSignature", "evidence"}:
            raise ValueError(f"Invalid review fields at row {i}")
        pid, book, ch = row["profile"], row["book"], row["chapter"]
        if (not isinstance(pid, str) or not re.fullmatch(r"yvp-[a-z0-9_-]+", pid)
                or not isinstance(book, str) or not re.fullmatch(r"[A-Z0-9]{3}", book)
                or type(ch) is not int or ch < 1):
            raise ValueError(f"Invalid review coordinate at row {i}")
        key = pid, book, ch
        if key in reviews:
            raise ValueError(f"Duplicate review for {pid} {book} {ch}")
        digest = row["chapterSignature"]
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid chapter signature for {pid} {book} {ch}")
        evidence = row["evidence"]
        if (not isinstance(evidence, str) or not re.fullmatch(r"docs/audits/[a-zA-Z0-9._-]+\.md", evidence)
                or not (root / evidence).is_file()):
            raise ValueError(f"Missing audit for {pid} {book} {ch}")
        reviews[key] = digest
    return reviews


def chapter_signals(profile, base, disputed=None):
    """Collect chapter deltas and the set of source verse numbers each touches."""
    maxima = dict(base["maxVerses"])
    touched = defaultdict(set)
    markers = defaultdict(list)
    for book, overrides in profile.get("maxVerseOverrides", {}).items():
        counts = list(maxima.get(book, []))
        for chapter, observed in overrides.items():
            ch = int(chapter)
            if ch > len(counts):
                counts.extend([0] * (ch - len(counts)))
            prior = counts[ch - 1]
            counts[ch - 1] = observed
            if prior != observed:
                touched[book, ch].update(range(min(prior, observed) + 1, max(prior, observed) + 1))
        maxima[book] = counts

    def add(ref, signal):
        span = parse_span(ref)
        for point in expand_span_points(span, maxima):
            touched[point.book, point.chapter].add(point.verse)
        for ch in range(span.start_chapter, span.end_chapter + 1):
            markers[span.book, ch].append(signal)

    for ref in profile.get("bridges", []):
        add(ref, ("bridge", ref))
    for omission in profile.get("omissions", []):
        add(omission["ref"], ("omission", omission["ref"], omission["reason"],
                             bool(omission.get("inFootnote")), omission.get("fallbackAnchor") or ""))
    for rule in profile.get("mappingOverrides", []):
        add(rule["source"], ("mapping", rule["source"], rule["target"], rule["kind"]))

    for (book, ch), refs in (disputed or {}).items():
        for ref in refs:
            span = parse_span(ref)
            for point in expand_span_points(span, maxima):
                if point.chapter == ch:
                    touched[book, ch].add(point.verse)

    for (book, ch), verses in touched.items():
        base_counts = base["maxVerses"].get(book, [])
        counts = maxima.get(book, [])
        evidence = {
            "baseScheme": base["id"],
            "baseMaximum": base_counts[ch - 1] if ch <= len(base_counts) else None,
            "profileMaximum": counts[ch - 1] if ch <= len(counts) else None,
            "markers": sorted(set(markers[book, ch])),
        }
        yield (book, ch), evidence, verses


def signature(evidence):
    data = json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(data).hexdigest()


def load_disputes(directory):
    """Read chapter pilot and structural pilot dispute records from each YVP profile directory."""
    disputes = defaultdict(set)
    for path in sorted(directory.glob("yvp-*/*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        if record.get("decision") != "dispute":
            continue
        profile_id = path.parent.name
        for row in record["disputes"]:
            span = parse_span(row["source"])
            for ch in range(span.start_chapter, span.end_chapter + 1):
                disputes[profile_id, span.book, ch].add(span.format())
    return disputes


def build_queue(profiles, schemes, reviews, disputes):
    sizes = Counter(p["fingerprint"] for p in profiles)
    groups = {}
    excluded = 0
    disputes_by_profile = defaultdict(dict)
    for (pid, book, ch), refs in disputes.items():
        disputes_by_profile[pid][book, ch] = refs

    for profile in profiles:
        pid, fp = profile["id"], profile["fingerprint"]
        base = schemes[profile["baseScheme"]]
        disputed = disputes_by_profile[pid]
        for (book, ch), evidence, verses in chapter_signals(profile, base, disputed):
            disagreement = sorted(disputed.get((book, ch), ()))
            sig = signature(evidence)
            if not disagreement and reviews.get((pid, book, ch)) == sig:
                excluded += 1
                continue
            # Disputes belong to a single edition even when other editions share its structure.
            key = (fp, book, ch, sig, pid if disagreement else None)
            if key not in groups:
                impact = len(verses)
                groups[key] = {
                    "book": book, "chapter": ch, "fingerprint": fp, "clusterSize": sizes[fp],
                    "impact": impact, "score": sizes[fp] * impact, "chapterSignature": sig,
                    "evidence": evidence, "disputedSources": disagreement, "profiles": [],
                }
            groups[key]["profiles"].append(pid)

    lanes = {"humanReview": [], "dualAgentVerification": []}
    for row in groups.values():
        row["profiles"].sort()
        lane = "humanReview" if row["disputedSources"] else "dualAgentVerification"
        lanes[lane].append(row)
    for rows in lanes.values():
        rows.sort(key=lambda row: (-len(row["disputedSources"]), -row["score"], -len(row["profiles"]),
                                   row["book"], row["chapter"], row["profiles"][0]))
    return {"profileCount": len(profiles), "clusterCount": len(sizes),
            "verifiedProfileChaptersExcluded": excluded,
            "queueSizes": {lane: len(rows) for lane, rows in lanes.items()}, **lanes}


def route(row):
    """Distinct next actions, not new verification or mapping decisions."""
    if row["disputedSources"]:
        return "humanReview"
    if not row["evidence"]["profileMaximum"]:
        return "sourceGap"
    if not row["evidence"]["baseMaximum"]:
        return "anchorGap"
    return "paired"


def shard_spec(value):
    match = re.fullmatch(r"([1-9][0-9]*)/([1-9][0-9]*)", value)
    if not match or int(match[1]) > int(match[2]):
        raise argparse.ArgumentTypeError("Expected I/N with 1 <= I <= N")
    return int(match[1]), int(match[2])


def target_marker_count(row):
    maximum = row["evidence"]["profileMaximum"]
    if not maximum:
        return 0
    signals = row["evidence"]["markers"]
    skipped = [m[1] for m in signals if m[0] == "omission"]
    bridges = [m[1] for m in signals if m[0] == "bridge"]
    return len(printed_markers(row["book"], row["chapter"], maximum, skipped, bridges))


def assignments(queue, *, shard=(1, 1), profile=None):
    """Expand ranked groups into stable, disjoint edition assignments."""
    index, total = shard
    assigned = {}
    for lane in ("humanReview", "dualAgentVerification"):
        for row in queue[lane]:
            action = route(row)
            for pid in row["profiles"]:
                if profile and profile != pid:
                    continue
                if pid not in assigned:
                    assigned[pid] = int(hashlib.sha256(pid.encode()).hexdigest(), 16) % total + 1
                if assigned[pid] == index:
                    yield action, pid, row


def workload(queue, *, select=None, limit=0, shard=(1, 1), profile=None):
    """Count edition-chapters before limiting; never assign a profile to two shards."""
    index, total = shard
    profiles = {route: set() for route in ROUTES}
    counts = Counter()
    markers = Counter()
    items = []
    for action, pid, row in assignments(queue, shard=shard, profile=profile):
        size = target_marker_count(row)
        profiles[action].add(pid)
        counts[action] += 1
        markers[action] += size
        if action == select and (not limit or len(items) < limit):
            items.append({"profile": pid, "targetMarkerCount": size, **{k: row[k] for k in (
                "book", "chapter", "chapterSignature", "evidence", "score", "disputedSources")}})
    result = {
        "shard": f"{index}/{total}",
        "pendingProfiles": len(set.union(*profiles.values())),
        "pendingProfileChapters": sum(counts.values()),
        "byRoute": {r: {"profiles": len(profiles[r]), "profileChapters": counts[r],
                        "targetMarkerCount": markers[r]} for r in ROUTES},
    }
    if profile:
        result["profile"] = profile
    if select:
        result.update(route=select, items=items, selectedMarkerCount=sum(i["targetMarkerCount"] for i in items))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles", type=Path, default=ROOT / "registry/profiles")
    parser.add_argument("--schemes", type=Path, default=ROOT / "data/compiled/schemes")
    parser.add_argument("--disputes", type=Path, default=ROOT / "data/disputes")
    parser.add_argument("--reviews", type=Path, default=ROOT / "data/yvp/verified-chapters.json")
    parser.add_argument("--limit", type=int, default=25, help="Maximum rows per queue (0 for all)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--summary", action="store_true", help="Count outstanding edition-chapters by action")
    mode.add_argument("--worklist", choices=ROUTES, help="Expand one action to individual edition-chapters")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--shard", type=shard_spec, metavar="I/N", help="Use one stable partition by profile")
    scope.add_argument("--profile", help="Limit a summary or worklist to a single profile ID")
    args = parser.parse_args(argv)
    if args.limit < 0:
        parser.error("--limit must be nonnegative")
    if (args.shard or args.profile is not None) and not (args.summary or args.worklist):
        parser.error("--shard and --profile require --summary or --worklist")
    try:
        profiles = [p for _, p in _load_validated_profiles(args.profiles)]
        if args.profile is not None and not any(p["id"] == args.profile for p in profiles):
            parser.error("Unknown profile")
        schemes = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in args.schemes.glob("*.json")}
        reviews = review_index(json.loads(args.reviews.read_text(encoding="utf-8")))
        result = build_queue(profiles, schemes, reviews, load_disputes(args.disputes))
        if args.summary or args.worklist:
            result = workload(result, select=args.worklist, limit=args.limit,
                              shard=args.shard or (1, 1), profile=args.profile)
        elif args.limit:
            for lane in ("humanReview", "dualAgentVerification"):
                result[lane] = result[lane][:args.limit]
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        parser.exit(1, f"Triage failed: {exc}\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
