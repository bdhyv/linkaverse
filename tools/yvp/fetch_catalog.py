#!/usr/bin/env python3
"""Fetch the public YouVersion Platform Bible catalog into data/yvp/catalog.json.

Stores public catalog metadata only (Bible id, abbreviation, title, language tag,
publisher name, book list, and bible.com deep link). Contains zero Scripture text.

Requires YVP_APP_KEY in the environment (free from https://platform.youversion.com).
Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path
from typing import Any

API_BASE = "https://api.youversion.com"


def fetch_page(app_key: str, page_token: str | None = None, page_size: int = 99) -> dict[str, Any]:
    params: list[tuple[str, str]] = [
        ("all_available", "true"),
        ("language_ranges[]", "*"),
        ("page_size", str(page_size)),
    ]
    if page_token:
        params.append(("page_token", page_token))
    url = f"{API_BASE}/v1/bibles?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(
        url,
        headers={
            "X-YVP-App-Key": app_key,
            "Accept": "application/json",
            "User-Agent": "linkaverse-catalog/0.1",
        },
    )
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_all_bibles(app_key: str) -> list[dict[str, Any]]:
    bibles: list[dict[str, Any]] = []
    seen_ids: set[int] = set()
    page_token: str | None = None
    while True:
        payload = fetch_page(app_key, page_token=page_token)
        for row in payload.get("data", []):
            bid = int(row["id"])
            if bid in seen_ids:
                continue
            seen_ids.add(bid)
            books = row.get("books") or []
            bibles.append(
                {
                    "id": bid,
                    "abbreviation": row.get("abbreviation") or row.get("localized_abbreviation") or "",
                    "title": row.get("title") or row.get("localized_title") or "",
                    "languageTag": row.get("language_tag") or "",
                    "publisherName": row.get("publisher_name"),
                    "bookCount": len(books),
                    "books": books,
                    "deepLink": row.get("youversion_deep_link") or f"https://www.bible.com/versions/{bid}",
                }
            )
        page_token = payload.get("next_page_token")
        if not page_token:
            break
    bibles.sort(key=lambda b: b["id"])
    return bibles


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("data/yvp/catalog.json"),
        help="Destination path for the catalog JSON.",
    )
    args = parser.parse_args(argv)

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        sys.stderr.write(
            "Error: set YVP_APP_KEY in your environment (get a free key at https://platform.youversion.com).\n"
        )
        return 1

    bibles = fetch_all_bibles(app_key)
    languages = sorted({b["languageTag"] for b in bibles if b["languageTag"]})
    doc = {
        "schemaVersion": "1.0.0",
        "source": "YouVersion Platform API (/v1/bibles?all_available=true)",
        "fetchedDate": date.today().isoformat(),
        "totalBibles": len(bibles),
        "totalLanguages": len(languages),
        "bibles": bibles,
    }
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(bibles)} Bibles across {len(languages)} languages to {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
