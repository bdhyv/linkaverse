#!/usr/bin/env python3
"""Batch-extract structural TranslationProfiles across filtered YouVersion Platform Bibles.

Reads data/yvp/catalog.json, filters by publisher, language prefix, minimum book
count, or ID range, skips profiles that already exist (unless --refresh), handles
HTTP 429 Retry-After politely, and calls tools/yvp/extract_profile.py logic directly.

Requires YVP_APP_KEY in the environment. Zero external dependencies.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import importlib.util
import json
import os
import sys
import threading
import time
import urllib.error
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


def _load_extractor():
    spec = importlib.util.spec_from_file_location(
        "extract_profile", REPO_ROOT / "tools/yvp/extract_profile.py"
    )
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def match_bible(
    row: dict[str, Any],
    publishers: set[str],
    languages: set[str],
    min_books: int | None,
    id_min: int | None,
    id_max: int | None,
    union_filters: bool,
) -> bool:
    bid = int(row["id"])
    if id_min is not None and bid < id_min:
        return False
    if id_max is not None and bid > id_max:
        return False

    checks: list[bool] = []
    if publishers:
        checks.append((row.get("publisherName") or "") in publishers)
    if languages:
        lt = row.get("languageTag") or ""
        checks.append(any(lt == lang or lt.startswith(lang + "-") for lang in languages))
    if min_books is not None:
        checks.append(int(row.get("bookCount", 0)) >= min_books)

    if not checks:
        return True
    return any(checks) if union_filters else all(checks)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publisher", action="append", default=[], help="Publisher name filter (repeatable).")
    parser.add_argument("--lang", action="append", default=[], help="Language tag prefix filter (repeatable).")
    parser.add_argument("--min-books", type=int, default=None, help="Minimum book count.")
    parser.add_argument("--id-min", type=int, default=None)
    parser.add_argument("--id-max", type=int, default=None)
    parser.add_argument(
        "--union",
        action="store_true",
        help="Match if ANY of --publisher, --lang, or --min-books matches (default: AND).",
    )
    parser.add_argument("--limit", type=int, default=None, help="Maximum Bibles to process in this run.")
    parser.add_argument("--delay", type=float, default=0.15, help="Delay between requests in seconds.")
    parser.add_argument("--workers", type=int, default=1, help="Concurrent extraction workers (default: 1).")
    parser.add_argument("--probe-omissions", action="store_true")
    parser.add_argument("--refresh", "--overwrite", action="store_true",
                        help="Include existing editions as .cache/yvp/drafts/ only; never replace registry files.")
    args = parser.parse_args(argv)
    if args.limit is not None and args.limit < 0:
        parser.error("--limit must be nonnegative")

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write("Error: set YVP_APP_KEY in your environment.\n")
        return 1

    catalog_path = REPO_ROOT / "data/yvp/catalog.json"
    if not catalog_path.exists():
        sys.stderr.write("Error: data/yvp/catalog.json not found. Run tools/yvp/fetch_catalog.py first.\n")
        return 1

    catalog = json.loads(catalog_path.read_text(encoding="utf-8"))["bibles"]
    selected = [
        b
        for b in catalog
        if match_bible(
            b,
            set(args.publisher),
            set(args.lang),
            args.min_books,
            args.id_min,
            args.id_max,
            args.union,
        )
    ]
    ext = _load_extractor()
    profiles_dir = REPO_ROOT / "registry/profiles"
    existing_yvp_ids: set[int] = set()
    if profiles_dir.exists():
        for p in profiles_dir.glob("yvp-*.json"):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                yid = data["externalIds"]["youversion"]
                if (type(yid) is not int or not p.stem.startswith(f"yvp-{yid}-")
                        or yid in existing_yvp_ids):
                    raise ValueError("inconsistent or duplicate YouVersion ID")
                existing_yvp_ids.add(yid)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                sys.stderr.write(f"Invalid registry profile {p.name}: {exc}\n")
                return 1

    extracted = 0
    drafts = 0
    skipped = 0
    failed = 0
    lock = threading.Lock()
    print(
        f"Selected {len(selected)} Bibles from catalog "
        f"(already extracted: {len(existing_yvp_ids)}, workers={max(1, args.workers)})."
    )

    to_process: list[tuple[int, dict[str, Any]]] = []
    for idx, row in enumerate(selected, 1):
        bid = int(row["id"])
        if not args.refresh and bid in existing_yvp_ids:
            skipped += 1
            continue
        to_process.append((idx, row))
    if args.limit is not None:
        to_process = to_process[:args.limit]
    if args.refresh:
        print("Existing editions will be written to .cache/yvp/drafts/; registry files are protected.")

    def process_one(item: tuple[int, dict[str, Any]]) -> str:
        idx, row = item
        bid = int(row["id"])
        cli_args = ["--bible-id", str(bid)]
        if args.probe_omissions:
            cli_args.append("--probe-omissions")

        status = "failed"
        for attempt in range(4):
            try:
                rc = ext.main(cli_args)
                if rc == 0:
                    status = "draft" if bid in existing_yvp_ids else "extracted"
                break
            except urllib.error.HTTPError as exc:
                if exc.code == 429:
                    retry_after = int(exc.headers.get("Retry-After", "10"))
                    with lock:
                        sys.stderr.write(
                            f"[{idx}/{len(selected)}] 429 on {bid}; sleeping {retry_after}s...\n"
                        )
                    time.sleep(min(retry_after, 60))
                    continue
                with lock:
                    sys.stderr.write(
                        f"[{idx}/{len(selected)}] HTTP {exc.code} on Bible {bid} ({row.get('abbreviation')}): skipping\n"
                    )
                status = "failed"
                break
            except Exception as exc:
                with lock:
                    sys.stderr.write(f"[{idx}/{len(selected)}] Error on Bible {bid}: {exc}\n")
                status = "failed"
                break

        if args.delay > 0:
            time.sleep(args.delay)
        return status

    workers = max(1, args.workers)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(process_one, item) for item in to_process]
        for fut in as_completed(futures):
            result = fut.result()
            if result == "extracted":
                extracted += 1
            elif result == "draft":
                drafts += 1
            else:
                failed += 1

    print(f"Done: extracted={extracted}, drafts={drafts}, skipped={skipped}, failed={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
