"""Replay reviewed numeric marker exceptions, never infer notices from short chapters."""

from __future__ import annotations

import re
from collections import defaultdict

from profile_counts import compute_fingerprint
from schema_checks import read_json


def _span(ref):
    m = re.fullmatch(r"([A-Z0-9]{3}) ([1-9][0-9]{0,3}):([1-9][0-9]{0,3})(?:-([1-9][0-9]{0,3}))?", ref)
    if not m or (m[4] and int(m[4]) <= int(m[3])):
        raise ValueError("Invalid numeric marker exception")
    return (m[1], int(m[2])), int(m[3]), int(m[4] or m[3])


def replay(profile, effective, record):
    """Rebuild the entire raw index, including notice-only tails trimmed by the registry."""
    groups = ("notice", "punctuation", "mixed", "overlap")
    if (not isinstance(record, dict)
            or set(record) != {"profile", "observed", "effective", "evidence", *groups}
            or record["profile"] != profile["id"]
            or record["effective"] != profile["fingerprint"]
            or compute_fingerprint(effective) != record["effective"]
            or not all(isinstance(record[g], list) for g in groups)):
        raise ValueError("Marker receipt does not match the effective profile")

    raw = {b: list(counts) for b, counts in effective.items()}
    reserved = defaultdict(set)
    for ref in profile.get("bridges", []):
        (b, ch), first, last = _span(ref)
        reserved[b, ch].update(range(first, last + 1))
        if effective[b][ch - 1] == last:
            raw[b][ch - 1] = first

    guards = {u["ref"] for u in profile.get("unmapped", []) if u.get("side", "both") == "both"}
    holds, notices = set(), set()
    for group in ("notice", "punctuation", "mixed"):
        for ref in record[group]:
            coord, first, last = _span(ref)
            b, ch = coord
            holds.add(coord)
            if not reserved[coord].isdisjoint(range(first, last + 1)):
                raise ValueError("Overlapping marker or printed bridge")
            reserved[coord].update(range(first, last + 1))
            maximum = effective[b][ch - 1] if ch <= len(effective[b]) else 0
            if last <= maximum:
                if ref not in guards:
                    raise ValueError("Interior or mixed marker requires a two-way abstention")
            elif first == maximum + 1 and group != "mixed":
                if not maximum:
                    notices.add(coord)
                if ch > len(raw[b]):
                    raw[b].extend([0] * (ch - len(raw[b])))
                raw[b][ch - 1] = first
            else:
                raise ValueError("Marker does not adjoin the effective chapter end")

    overlaps = defaultdict(list)
    for ref in record["overlap"]:
        coord, first, last = _span(ref)
        overlaps[coord].append((first, last))
    for (b, ch), spans in overlaps.items():
        if (f"{b} {ch}" not in guards or (b, ch) in holds or len(spans) != 2
                or spans[0][0] != spans[1][0] or spans[0][1] >= spans[1][1]
                or raw[b][ch - 1] != spans[0][0]):
            raise ValueError("Ambiguous terminal opening requires a guarded chapter")
        holds.add((b, ch))
    if compute_fingerprint(raw) != record["observed"]:
        raise ValueError("Marker receipt does not reproduce the observed index")
    return {"observed": record["observed"], "holds": holds, "notices": notices}


def load(root, profiles, table_for):
    receipts = {}
    for path in sorted((root / "data/yvp/marker-exceptions").glob("*.json")):
        record = read_json(path)
        pid = path.stem
        receipts[pid] = replay(profiles[pid], table_for(profiles[pid]), record)
        if (not re.fullmatch(r"docs/audits/[a-z0-9-]+\.md", record["evidence"])
                or not (root / record["evidence"]).is_file()):
            raise ValueError("Missing marker audit")
    return receipts
