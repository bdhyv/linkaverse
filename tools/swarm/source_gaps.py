#!/usr/bin/env python3
"""Group source gaps and compare local count tables. Only --fetch reads live indexes."""

from __future__ import annotations

import argparse
import json
import os
import re
import stat
import sys
from collections import Counter, defaultdict
from itertools import groupby
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from review_plan import Campaign
import index_audit
import triage
from witness_packets import cache_path, write_packet

MAX_BYTES = 1 << 20
MAX_BOOKS = 256
MAX_NUMBER = 9999
MAX_RUNS = 100
MAX_EXAMPLES = 10


class ReportError(ValueError):
    """Only fixed, input-free diagnostics may be displayed by the CLI."""


def _unique_keys(pairs):
    table = dict(pairs)
    if len(table) != len(pairs):
        raise ValueError("Duplicate index key")
    return table


def read_index(path):
    """Only a missing file means no observation. Never trim or pad a receipt."""
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode):
        raise ReportError("Expected a regular index file.")
    with path.open("rb") as stream:
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ReportError("Index exceeds 1 MiB.")
    try:
        table = json.loads(data.decode("utf-8"), object_pairs_hook=_unique_keys)
    except (ValueError, RecursionError):
        raise ReportError("Invalid UTF-8 JSON or duplicate index key.") from None
    return validate_table(table)


def validate_table(table):
    if not isinstance(table, dict) or not 1 <= len(table) <= MAX_BOOKS:
        raise ReportError("Expected a nonempty index with at most 256 books.")
    for book, counts in table.items():
        if (not re.fullmatch("[A-Z0-9]{3}", book) or not isinstance(counts, list)
                or not 1 <= len(counts) <= MAX_NUMBER
                or any(type(n) is not int or not 0 <= n <= MAX_NUMBER for n in counts)
                or not any(counts)):
            raise ReportError("Invalid index book code or chapter counts.")
    return table


def collect(campaign, directory, *, profile=None, all_profiles=False):
    """Bounded, create-only snapshot. Never request passages or change the registry."""
    if bool(profile) == all_profiles or (profile and profile not in campaign.profiles):
        raise ReportError("Select --profile ID or --all for index collection.")
    selected = sorted({pid for route, pid, _ in triage.assignments(campaign.queue, profile=profile)
                       if route == "sourceGap"})
    if not 1 <= len(selected) <= 100:
        raise ReportError("Select between 1 and 100 source-gap editions.")
    paths = {}
    for pid in selected:
        bid = index_audit.edition_id(campaign.profiles[pid])
        path = cache_path(directory / f"{pid}.json")
        if bid not in campaign.catalog or path.exists():
            raise ReportError("Expected catalog editions and fresh destinations under .cache/.")
        paths[bid] = path
    key = os.environ.get("YVP_APP_KEY", "").strip()
    if not key:
        raise ReportError("Set YVP_APP_KEY for --fetch.")
    for bid, path in paths.items():
        table = validate_table(index_audit.fetch_index(bid, key))
        write_packet(path, table, create_only=True)


def _receipt(profile, observed, markers=None):
    audit = index_audit.compare(profile, observed)
    if audit["recordedMatchesObserved"]:
        status = "rawMatch"
    elif audit["recordedMatchesAdjusted"]:
        status = "bridgeAdjustedMatch"
    elif (markers and markers["observed"] == audit["observed"]
          and not audit["bridgeConflicts"] and not audit["decisionConflicts"]):
        # A separately validated numeric replay, not a raw match. The raw
        # table still contains positive openings for editorial notices.
        status = "markerReceiptMatch"
    else:
        status = "changedIndex"
    return {
        "indexStatus": status,
        "registryMatchesAdjusted": audit["registryMatchesAdjusted"],
        "registryMatchesRecorded": audit["recorded"] == audit["reconstructed"],
        "bridgeConflicts": len(audit["bridgeConflicts"]),
        "decisionConflicts": len(audit["decisionConflicts"]),
    }


def _runs(chapters):
    # In each contiguous run the chapter minus its sorted position is constant.
    for _, group in groupby(enumerate(sorted(chapters)), key=lambda pair: pair[1] - pair[0]):
        yield [ch for _, ch in group]


def _check_run(chapters, counts, receipt, notices=()):
    status = receipt["indexStatus"]
    if status in ("notChecked", "missingTable"):
        return {status: len(chapters)}, []
    if counts is None:
        return {"missingBook": len(chapters)}, []
    # Even a matching raw digest may accompany a stale sparse registry overlay.
    consistent = (status in ("rawMatch", "bridgeAdjustedMatch")
                  and receipt["registryMatchesAdjusted"] and receipt["registryMatchesRecorded"]
                  and not receipt["bridgeConflicts"] and not receipt["decisionConflicts"])
    totals = Counter()
    examples = []
    for ch in chapters:
        if status == "markerReceiptMatch" and ch in notices:
            totals["noticeOnly"] += 1
        elif ch <= len(counts) and counts[ch - 1]:
            totals["observedPresent"] += 1
            if len(examples) < MAX_EXAMPLES:
                examples.append({"chapter": ch, "maximum": counts[ch - 1]})
        else:
            totals["confirmedAbsent" if consistent else "unconfirmedAbsent"] += 1
    return dict(totals), examples


def report(campaign, *, profile=None, indexes=None, limit=None, offset=0):
    """Count every sourceGap in scope, even when only showing one page of runs."""
    if profile is not None and profile not in campaign.profiles:
        raise ReportError("Unknown YVP profile.")
    if indexes is not None and not indexes.is_dir():
        raise ReportError("Expected an existing index directory.")
    if (type(offset) is not int or offset < 0 or (offset and limit is None)
            or (limit is not None and (type(limit) is not int or not 1 <= limit <= MAX_RUNS))):
        raise ReportError("Use --list with a nonnegative offset and limit of 1 to 100.")

    gaps = defaultdict(lambda: defaultdict(list))
    for route, pid, row in triage.assignments(campaign.queue, profile=profile):
        if route == "sourceGap":
            gaps[pid][row["book"]].append(row["chapter"])

    editions, chapters = Counter(), Counter()
    runs = books = missing_books = 0
    items = []
    for pid, by_book in sorted(gaps.items()):
        edition = campaign.profiles[pid]
        markers = campaign.marker_receipts.get(pid)
        observed = None
        receipt = {"indexStatus": "notChecked"}
        if indexes is not None:
            observed = read_index(indexes / f"{pid}.json")
            receipt = _receipt(edition, observed, markers) if observed is not None else {"indexStatus": "missingTable"}
        editions[receipt["indexStatus"]] += 1
        for book, numbers in sorted(by_book.items()):
            books += 1
            counts = observed.get(book) if observed is not None else None
            notices = {ch for b, ch in markers["notices"] if b == book} if markers else set()
            if observed is not None and counts is None:
                missing_books += 1
            for run in _runs(numbers):
                totals, examples = _check_run(run, counts, receipt, notices)
                chapters.update(totals)
                if limit is not None and runs >= offset and len(items) < limit:
                    items.append({
                        "profile": pid, "youversionId": index_audit.edition_id(edition),
                        "book": book, "firstChapter": run[0], "lastChapter": run[-1],
                        **receipt, "byStatus": totals, "presentExamples": examples,
                    })
                runs += 1

    result = {
        "profiles": len(gaps), "profileBooks": books, "runs": runs,
        "profileChapters": sum(chapters.values()), "missingProfileBooks": missing_books,
        "profilesByIndex": dict(sorted(editions.items())), "chaptersByStatus": dict(sorted(chapters.items())),
    }
    if limit is not None:
        result.update(offset=offset, items=items)
    return result


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse's default diagnostic may echo an arbitrary argument.
        self.exit(2, "Invalid source gap arguments; see --help.\n")


def main(argv=None):
    parser = _Parser(prog="source_gaps.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("--profile", help="Restrict to one registered YVP profile")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--indexes", type=Path, metavar="DIR", help="Raw <profile-id>.json count tables")
    mode.add_argument("--fetch", type=Path, metavar="DIR", help="Save live count tables to a fresh cache directory")
    parser.add_argument("--all", action="store_true", help="Explicitly fetch all source-gap editions (max 100)")
    parser.add_argument("--list", action="store_true", help="Include contiguous gap runs")
    parser.add_argument("--limit", type=int, help=f"Runs per page (default 25, maximum {MAX_RUNS})")
    parser.add_argument("--offset", type=int, help="Skip this many runs (default 0)")
    args = parser.parse_args(argv)
    if not args.list and (args.limit is not None or args.offset is not None):
        parser.error("Pagination requires --list")
    if args.all and not args.fetch:
        parser.error("--all requires --fetch")
    limit = args.limit if args.limit is not None else 25
    if not 1 <= limit <= MAX_RUNS or (args.offset or 0) < 0:
        parser.error("Invalid pagination")
    try:
        campaign = Campaign.load()
        if args.fetch:
            collect(campaign, args.fetch, profile=args.profile, all_profiles=args.all)
        result = report(campaign, profile=args.profile, indexes=args.indexes or args.fetch,
                        limit=limit if args.list else None, offset=args.offset or 0)
    except ReportError as exc:
        parser.exit(1, f"Source gap report failed: {exc}\n")
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, RecursionError):
        parser.exit(1, "Source gap report failed; check registry and index tables.\n")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
