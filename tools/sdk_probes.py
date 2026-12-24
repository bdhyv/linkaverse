#!/usr/bin/env python3
"""Emit transient Python results for SDK differential tests, not mapping evidence."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "packages/python"))
from linkaverse import LinkaverseEngine


def probes(engine):
    """Probe both ends of the edition edge, including one impossible source per edition."""
    for node_id, node in sorted(engine._nodes.items()):
        parent = node.parent_id
        if parent is None:
            continue
        if node.profile:
            profile = node.profile
            book, chapter, limit = next(
                (book, ch, count) for book, chapters in sorted(node.max_verses.items())
                for ch, count in enumerate(chapters, 1) if count
            )
            # Walk all the way to the root and back, including otherwise plain profiles.
            ref = f"{book} {chapter}:1"
            yield node_id, "org", ref
            yield "org", node_id, ref
            yield node_id, parent, f"{book} {chapter}:{limit + 1}"
            for ref in sorted(profile.omissions):
                yield parent, node_id, ref
                yield node_id, parent, ref
            for span in profile.bridges:
                yield parent, node_id, span.end_point.format()
                yield node_id, parent, span.format()
            rules = profile.mapping_overrides
        else:
            rules = engine.schemes[node_id].mappings
        for rule in rules:
            yield node_id, parent, rule.source.format()
            yield parent, node_id, rule.target.format()


def build(engine):
    # Derive expected numeric lookup from registered YVP editions, not from the
    # index under test. A curated counterpart can share an external Bible ID.
    aliases = {}
    for pid, profile in sorted(engine.profiles.items()):
        if not pid.startswith("yvp-"):
            continue
        bible_id = int(pid.split("-", 2)[1])
        if (bible_id in aliases or profile.youversion_id != bible_id
                or engine.profile_id_for_youversion(bible_id) != pid):
            raise ValueError(f"inconsistent YouVersion lookup for {pid}")
        aliases[bible_id] = pid

    cases = []
    for source, target, ref in sorted(set(probes(engine))):
        r = engine.resolve(ref, source, target)
        cases.append({
            "source": source, "target": target, "sourceRef": ref, "status": r.status,
            "targets": [span.format() for span in r.targets],
            "fallback": r.fallback.to_dict() if r.fallback else None,
            "hops": [hop.to_dict() for hop in r.hops],
        })
    if not aliases or not cases:
        raise ValueError("empty differential corpus")
    return {"aliases": aliases, "cases": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", action="store_true", help="Show only coverage counts.")
    args = parser.parse_args()
    engine = LinkaverseEngine.from_directories()
    data = build(engine)
    if args.summary:
        data = {"profiles": len(engine.profiles), "aliases": len(data["aliases"]),
                "cases": len(data["cases"]), "statuses": Counter(c["status"] for c in data["cases"])}
    print(json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    main()
