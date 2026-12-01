#!/usr/bin/env python3
"""Rank outstanding YouVersion chapter checks and reviewer disputes. See docs/swarm-verification.md."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages/python"))
sys.path.insert(0, str(ROOT / "tools/yvp"))

from cluster_fingerprints import _load_validated_profiles
from linkaverse.ref import expand_span_points, parse_span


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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles", type=Path, default=ROOT / "registry/profiles")
    parser.add_argument("--schemes", type=Path, default=ROOT / "data/compiled/schemes")
    parser.add_argument("--disputes", type=Path, default=ROOT / "data/disputes")
    parser.add_argument("--reviews", type=Path, default=ROOT / "data/yvp/verified-chapters.json")
    parser.add_argument("--limit", type=int, default=25, help="Maximum rows per queue (0 for all)")
    args = parser.parse_args(argv)
    if args.limit < 0:
        parser.error("--limit must be nonnegative")
    try:
        profiles = [p for _, p in _load_validated_profiles(args.profiles)]
        schemes = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in args.schemes.glob("*.json")}
        reviews = {(r["profile"], r["book"], r["chapter"]): r["chapterSignature"]
                   for r in json.loads(args.reviews.read_text(encoding="utf-8"))}
        result = build_queue(profiles, schemes, reviews, load_disputes(args.disputes))
    except (OSError, ValueError, KeyError, IndexError, TypeError) as exc:
        parser.exit(1, f"Triage failed: {exc}\n")
    if args.limit:
        for lane in ("humanReview", "dualAgentVerification"):
            result[lane] = result[lane][:args.limit]
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
