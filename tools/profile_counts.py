"""Encode a complete observed edition as sparse changes to a base table."""

from __future__ import annotations

import hashlib
import json
import re


def compute_fingerprint(max_verses: dict[str, list[int]]) -> str:
    canonical = json.dumps(max_verses, sort_keys=True, separators=(",", ":"))
    return "sha256:" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def chapter_overrides(observed: dict[str, list[int]], base: dict[str, list[int]]) -> dict[str, dict[str, int]]:
    """Missing books belong to the canon; missing chapters need explicit zeros.

    Call only with the full index for the edition being imported, never a
    chapter probe. Keep the original lengths for fingerprinting and scoring.
    """
    overrides = {}
    for book, counts in sorted(observed.items()):
        if (not re.fullmatch(r"[A-Z0-9]{3}", book) or not isinstance(counts, list) or not counts
                or any(type(n) is not int or n < 0 for n in counts)):
            raise ValueError(f"Invalid chapter counts for {book}")
        inherited = base.get(book, [])
        changes = {str(i + 1): n for i, n in enumerate(counts)
                   if i >= len(inherited) or n != inherited[i]}
        # No override means "inherit", not "absent". Do not resurrect the
        # rest of a partial book when a consumer overlays this sparse table.
        for i in range(len(counts), len(inherited)):
            if inherited[i]:
                changes[str(i + 1)] = 0
        if changes:
            overrides[book] = changes
    return overrides
