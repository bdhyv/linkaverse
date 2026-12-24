#!/usr/bin/env python3
"""Prepare private worker packets or compare two sets of responses offline.

All private directories use <planId>.json. No workers are run or reviews approved.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/swarm"))

import adjudicate
import chapter_pilot
import review_batch
from review_plan import Campaign, MAX_FETCH
from witness_packets import cache_path, write_packet


def read(path):
    return adjudicate.load_response(path.read_text(encoding="utf-8"))


def compare(packet, paths):
    missing = [name for name, path in zip(("A", "B"), paths) if not path.exists()]
    if missing:
        return {"decision": "missing", "missingWorkers": missing}
    try:
        answers = [read(path) for path in paths]
        for answer in answers:
            if not isinstance(answer, dict) or answer.get("planId", packet["planId"]) != packet["planId"]:
                return {"decision": "invalid"}
        result = chapter_pilot.compare(packet, answers, adjudicate)
    except (OSError, ValueError, TypeError, KeyError, IndexError, RecursionError):
        return {"decision": "invalid"}

    # Neither the workers' payloads nor rejection diagnostics are safe to publish.
    if result["decision"] == "consensus":
        fields = ("verifiedCount", "mappedCount", "abstentionCount", "alignments")
    elif result["decision"] == "dispute":
        fields = ("disputeCount", "disputes")
    else:
        return {"decision": "invalid"}
    return {k: result[k] for k in ("decision", "reviewChecks", *fields)}


def conflicting_plans(rows):
    """Find collisions between individually unanimous chapters of the same edition.

    Planned anchors are plain base chapters. Two distinct parts can coexist,
    but a whole verse and a part cannot both be assigned without review.
    Shared targets within a single merge were already checked by adjudicate.
    """
    claims = defaultdict(lambda: defaultdict(set))
    for row in rows:
        if row["decision"] != "consensus":
            continue
        for alignment in row["alignments"]:
            for ref in alignment["targets"]:
                whole = ref.rstrip("abcdefghijklmnopqrstuvwxyz")
                claims[row["profile"], whole][ref[len(whole):]].add(row["planId"])
    conflicts = set()
    for parts in claims.values():
        if "" in parts:
            plans = set().union(*parts.values())
            if len(plans) > 1:
                conflicts.update(plans)
        else:
            for plans in parts.values():
                if len(plans) > 1:
                    conflicts.update(plans)
    return conflicts


def run(campaign, manifest, directory, *, prepare=None, responses=None):
    if (prepare is None) == (responses is None) or (responses is not None and len(responses) != 2):
        raise ValueError("Choose a packet directory or two response directories")
    items = review_batch.select(campaign, read(manifest))
    if not 1 <= len(items) <= MAX_FETCH:
        raise ValueError("Invalid review batch size")

    # Resolve every private path and reject aliases, including hard links across
    # different chapters. Missing files still reserve their resolved names.
    seen = set()

    def reserve(path):
        if path.parent.exists() and not path.parent.is_dir():
            raise ValueError("Expected a directory for batch files")
        if path.exists():
            stat = path.stat()
            key = stat.st_dev, stat.st_ino
        else:
            key = path
        if key in seen:
            raise ValueError("Batch files must be distinct")
        seen.add(key)
        return path

    reserve(manifest)
    pending = []
    rows = []
    counts = {"prepared": 0} if prepare else dict.fromkeys(("consensus", "dispute", "missing", "invalid"), 0)
    for item in items:
        name = item["planId"] + ".json"
        pair = read(reserve(cache_path(directory / name)))
        summary, packet = review_batch.prepare_pair(campaign, item, pair)
        row = {k: item[k] for k in ("profile", "book", "chapter", "planId", "chapterSignature",
                                    "baseScheme", "targetBibleId", "anchorBibleId", "anchorBook", "anchorChapters")}
        row.update({k: summary[k] for k in ("packetId", "targetCount", "anchorCount")})
        row["rubricVersion"] = packet["rubric"]["version"]
        if prepare:
            destination = reserve(cache_path(prepare / name))
            if destination.exists():
                raise ValueError("Packet already exists")
            pending.append((destination, packet))
            row["decision"] = "prepared"
        else:
            paths = [reserve(cache_path(folder / name)) for folder in responses]
            row.update(compare(packet, paths))
        counts[row["decision"]] += 1
        rows.append(row)

    # No private output until even the last pair and destination have passed.
    for destination, packet in pending:
        write_packet(destination, packet, create_only=True)
    conflicts = conflicting_plans(rows)
    if conflicts:
        counts["consensus"] -= len(conflicts)
        counts["conflict"] = len(conflicts)
        for row in rows:
            if row["planId"] in conflicts:
                row["decision"] = "conflict"
    return {"mode": "prepare" if prepare else "responses", "counts": counts, "items": rows}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True, help="Current review_plan.py batch or candidate list")
    parser.add_argument("--directory", type=Path, default=ROOT / ".cache/swarm/planned",
                        help="Private pairs saved by review_batch.py")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", type=Path, metavar="DIR", help="Write new private packets under .cache/")
    mode.add_argument("--responses", type=Path, nargs=2, metavar=("A", "B"),
                      help="Compare independent responses from two directories under .cache/")
    args = parser.parse_args(argv)
    try:
        result = run(Campaign.load(), args.manifest, args.directory, prepare=args.prepare, responses=args.responses)
    except (OSError, ValueError, TypeError, KeyError, IndexError, RuntimeError):
        # Files, parser messages and even duplicate field names can contain private data.
        parser.exit(1, "Review failed: check the current manifest, private pairs and distinct cache paths.\n")
    print(json.dumps(result, indent=2))
    return 0 if args.prepare or result["counts"]["consensus"] == len(result["items"]) else 2


if __name__ == "__main__":
    raise SystemExit(main())
