#!/usr/bin/env python3
"""Reconcile YVP chapter counts without modifying profiles or downloading passages.

Offline by default. Compare one registered edition with --draft PATH or
--live --bible-id ID. Use --live --limit N for the first N discrepancies.
For the offline ledger and paired refresh drafts, run reconcile_index.py.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/yvp"))

from bridge_bounds import (compute_fingerprint, reconstruct_profile_max_verses,
                           scheme_maxima, terminal_extensions)
from cluster_fingerprints import FINGERPRINT_RE, _load_validated_profiles
from extract_profile import api_get, parse_index_structure
from linkaverse.model import NT_27_BOOKS, PROTESTANT_66_BOOKS
from profile_coordinates import checked_span, validate_coordinates


def edition_id(profile):
    bid = profile["externalIds"]["youversion"]
    if (type(bid) is not int or bid <= 0
            or not re.fullmatch(rf"yvp-{bid}-[a-z0-9_-]+", profile["id"])):
        raise ValueError("Profile name and numeric YouVersion ID must agree")
    return bid


def profile_table(profile, base):
    """Validate structural inputs before expanding sparse chapter overrides."""
    canon = profile["canon"]
    books = canon.get("books")
    if canon["type"] == "custom":
        if (not isinstance(books, list) or not books
                or not all(isinstance(b, str) and re.fullmatch("[A-Z0-9]{3}", b) for b in books)
                or len(set(books)) != len(books)):
            raise ValueError("Expected a nonempty custom canon with distinct book codes")
    else:
        books = {"nt_only": NT_27_BOOKS, "protestant_66": PROTESTANT_66_BOOKS}.get(canon["type"])
        if books is None or "books" in canon:
            raise ValueError("Use an explicit custom canon for nonstandard YVP book lists")
    for book, changes in profile.get("maxVerseOverrides", {}).items():
        if book not in books:
            raise ValueError(f"Override outside edition canon: {book}")
        for ch, count in changes.items():
            if not re.fullmatch("[1-9][0-9]*", ch) or type(count) is not int or count < 0:
                raise ValueError(f"Invalid chapter override: {book} {ch}")
    table = reconstruct_profile_max_verses(profile, base)
    if set(table) != set(books):
        raise ValueError("Edition canon contains a book with no indexed chapters")
    return table


def discrepancies(profiles, bases):
    """Pin both sides of a mismatch. A known ID alone is never an exemption."""
    seen, result = set(), {}
    for profile in profiles:
        pid = profile["id"]
        try:
            bid = edition_id(profile)
            if bid in seen:
                raise ValueError("Duplicate YouVersion ID")
            seen.add(bid)
            if not FINGERPRINT_RE.fullmatch(profile["fingerprint"]):
                raise ValueError("Invalid index fingerprint")
            table = profile_table(profile, bases[profile["baseScheme"]])
            digest = compute_fingerprint(table)
            if digest != profile["fingerprint"]:
                result[pid] = {"recorded": profile["fingerprint"], "reconstructed": digest}
        except (TypeError, KeyError, AttributeError, ValueError) as exc:
            raise ValueError(f"{pid}: {exc}") from exc
    return result


def check_baseline(actual, baseline):
    if not isinstance(baseline, dict):
        return ["Expected an index discrepancy ledger"]
    errors = []
    for pid in sorted(actual.keys() | baseline.keys()):
        if pid not in actual:
            errors.append(f"{pid}: stale index discrepancy; verify the resolution and retire the entry")
        elif actual[pid] != baseline.get(pid):
            errors.append(f"{pid}: new or changed index discrepancy; run tools/yvp/index_audit.py")
    return errors


def _check_abstention(ref, table):
    if ":" in ref:
        checked_span(ref, table)
        return
    book, _, chapter = ref.partition(" ")
    counts = table.get(book, [])
    if not counts:
        raise ValueError("Missing book")
    if chapter and (not 1 <= int(chapter) <= len(counts) or not counts[int(chapter) - 1]):
        raise ValueError("Outside indexed chapters")


def decision_conflicts(profile, adjusted, base):
    """Locate records at risk without changing their direction or adopting the draft base."""
    conflicts = []
    for field in ("omissions", "mappingOverrides"):
        for i, row in enumerate(profile.get(field, [])):
            try:
                validate_coordinates({field: [row]}, adjusted, base)
            except ValueError as exc:
                conflicts.append({"field": field, "index": i, "reason": str(exc).split(": ", 1)[-1]})
    if not conflicts:
        # A longer intervening chapter can introduce overlapping source claims.
        try:
            validate_coordinates({k: profile.get(k, []) for k in ("omissions", "mappingOverrides")},
                                 adjusted, base)
        except ValueError as exc:
            conflicts.append({"reason": str(exc)})
    for i, row in enumerate(profile.get("unmapped", [])):
        for side, table in (("source", adjusted), ("parent", base)):
            if row.get("side", "both") in ("both", side):
                # A whole-book barrier can also block pass-through from a
                # more distant ancestor (e.g. org EST via vul into CPDV).
                # It does not assert that the intermediate parent has this
                # book. Explicit parent claims and numbered refs still must fit.
                ref = row["ref"]
                if (side == "parent" and row.get("side", "both") == "both"
                        and ref not in base and adjusted.get(ref)):
                    continue
                try:
                    _check_abstention(ref, table)
                except ValueError:
                    conflicts.append({"field": "unmapped", "index": i, "side": side,
                                      "reason": f"Outside indexed bounds: {row['ref']}"})
    return conflicts


def compare(profile, observed):
    """Show both raw and bridge-adjusted evidence; never infer a verse alignment."""
    if not observed:
        raise ValueError("No indexed books; cannot infer an empty edition")
    base = scheme_maxima(profile["baseScheme"])
    current = profile_table(profile, base)
    # Check the set together first: two overlapping spans must not compete to
    # extend the same observed opening position.
    if terminal_extensions(profile.get("bridges", []), current):
        raise ValueError("Printed bridge exceeds registry bounds")
    adjusted = {b: list(counts) for b, counts in observed.items()}
    extensions, conflicts = [], []
    for ref in profile.get("bridges", []):
        try:
            changes = terminal_extensions([ref], observed)
        except ValueError:
            conflicts.append(ref)
            continue
        for (book, ch), end in changes.items():
            adjusted[book][ch - 1] = end
            extensions.append(ref)
    deltas = []
    for book in sorted(current.keys() & adjusted.keys()):
        for ch, (old, new) in enumerate(zip_longest(current[book], adjusted[book]), 1):
            if old != new:
                deltas.append({"book": book, "chapter": ch, "registry": old, "observed": new})
    raw, normalized = compute_fingerprint(observed), compute_fingerprint(adjusted)
    return {
        "profile": profile["id"], "youversionId": edition_id(profile),
        "recorded": profile["fingerprint"], "reconstructed": compute_fingerprint(current),
        "observed": raw, "bridgeAdjusted": normalized,
        "recordedMatchesObserved": profile["fingerprint"] == raw,
        "recordedMatchesAdjusted": profile["fingerprint"] == normalized,
        "registryMatchesAdjusted": current == adjusted,
        "registryOnlyBooks": sorted(current.keys() - adjusted.keys()),
        "observedOnlyBooks": sorted(adjusted.keys() - current.keys()),
        "terminalExtensions": sorted(extensions), "bridgeConflicts": sorted(conflicts),
        "decisionConflicts": decision_conflicts(profile, adjusted, base),
        "chapterDifferences": deltas,
    }


class StaleDraftFingerprint(ValueError):
    """The draft's structural data and fingerprint disagree."""


def draft_table(draft):
    edition_id(draft)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", draft["baseScheme"]):
        raise ValueError("Invalid draft base scheme")
    # Bound sparse expansion before allocating a list based on an external key.
    for changes in draft.get("maxVerseOverrides", {}).values():
        for ch, count in changes.items():
            if not re.fullmatch("[1-9][0-9]{0,3}", ch) or type(count) is not int or not 0 <= count <= 9999:
                raise ValueError("Invalid or oversized draft chapter override")
    base = scheme_maxima(draft["baseScheme"])
    table = profile_table(draft, base)
    if compute_fingerprint(table) != draft["fingerprint"]:
        raise StaleDraftFingerprint("Draft does not reproduce its own index fingerprint")
    if terminal_extensions(draft.get("bridges", []), table):
        raise ValueError("Printed bridge exceeds draft bounds")
    validate_coordinates(draft, table, base)
    return table


def fetch_index(bid, key):
    payload = api_get(f"/v1/bibles/{bid}/index", key)
    if not isinstance(payload, dict) or not isinstance(payload.get("books"), list):
        raise ValueError("Expected an edition index with a list of books")
    if any(str(payload[k]) != str(bid) for k in ("id", "bible_id") if k in payload):
        raise ValueError("Index response belongs to another edition")
    for book in payload["books"]:
        chapters = [int(c["id"]) for c in book.get("chapters", []) if str(c.get("id", "")).isdigit()]
        if len(set(chapters)) != len(chapters):
            raise ValueError("Duplicate indexed chapter")
    counts, order = parse_index_structure(payload)
    if len(set(order)) != len(order):
        raise ValueError("Duplicate indexed book")
    return counts


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-dir", type=Path, default=ROOT / "registry/profiles")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--live", action="store_true", help="Read only /index, never passages")
    mode.add_argument("--draft", type=Path, help="Compare a freshly extracted structural draft by numeric ID")
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument("--bible-id", type=int, help="Inspect one ID even if the fingerprint matches")
    scope.add_argument("--limit", type=int, help="First N mismatches, sorted by profile ID")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if args.live and args.bible_id is None and args.limit is None:
        parser.error("--live requires --bible-id or --limit")
    if args.draft and args.limit is not None:
        parser.error("--draft compares a single edition")

    try:
        profiles = [p for _, p in _load_validated_profiles(args.profiles_dir)]
        if not profiles:
            raise ValueError("No registered YVP profiles")
        bases = {sid: scheme_maxima(sid) for sid in {p["baseScheme"] for p in profiles}}
        drift = discrepancies(profiles, bases)
        by_id = {edition_id(p): p for p in profiles}
        observed_draft = None
        if args.draft:
            draft = json.loads(args.draft.read_text(encoding="utf-8"))
            bid = edition_id(draft)
            if args.bible_id is not None and args.bible_id != bid:
                raise ValueError("Draft does not match requested Bible ID")
            observed_draft = draft_table(draft)
            args.bible_id = bid
        if args.bible_id is not None:
            if args.bible_id not in by_id:
                raise ValueError("Unknown registered Bible ID")
            selected = [by_id[args.bible_id]]
        else:
            selected = [p for p in profiles if p["id"] in drift][:args.limit]

        key = os.environ.get("YVP_APP_KEY", "").strip()
        if args.live and not key:
            raise ValueError("Set YVP_APP_KEY for --live")
        items = []
        for p in selected:
            bid = edition_id(p)
            if observed_draft is not None or args.live:
                observed = observed_draft if observed_draft is not None else fetch_index(bid, key)
                items.append(compare(p, observed))
            else:
                items.append({"profile": p["id"], "youversionId": bid, "baseScheme": p["baseScheme"],
                              "reproduces": p["id"] not in drift, **drift.get(p["id"], {})})
        print(json.dumps({"profileCount": len(profiles), "discrepancyCount": len(drift),
                          "mode": "live" if args.live else "draft" if args.draft else "offline",
                          "items": items}, indent=2))
    except urllib.error.HTTPError as exc:
        exc.close()
        parser.exit(1, f"Index request failed for Bible {bid}: HTTP {exc.code}\n")
    except (OSError, KeyError, AttributeError, TypeError, ValueError) as exc:
        parser.exit(1, f"Index audit failed: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
