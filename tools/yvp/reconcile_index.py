#!/usr/bin/env python3
"""Report the pinned YVP index backlog against local refresh drafts and tasks.

Offline and read-only. A comparison is evidence for review, never a repair.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/yvp"))

from cluster_fingerprints import _load_validated_profiles
from extract_profile import slugify
from index_audit import (StaleDraftFingerprint, check_baseline, compare, discrepancies,
                         draft_table, edition_id, scheme_maxima)
from swarm.prefilter import prefilter_structure


def _unique_keys(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Expected a regular file")
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_keys)


def _refresh(profile, path, tasks):
    """Check the two files emitted together by extract_profile.py."""
    try:
        draft = _read(path)
        bid = edition_id(draft)
        if (bid != edition_id(profile) or draft["id"] != path.stem
                or draft["id"] != f"yvp-{bid}-{slugify(draft['abbreviation'])}"
                or not draft["language"] or draft["language"].lower() != profile["language"].lower()):
            return {"status": "draft_identity_mismatch"}
        if (draft["schemaVersion"] != "1.0.0" or "bridges" not in draft or "omissions" not in draft
                or "maxVerseOverrides" not in draft or draft["mappingOverrides"] != []
                or draft.get("unmapped", []) != []):
            return {"status": "not_extractor_draft"}
        observed = draft_table(draft)
    except StaleDraftFingerprint:
        return {"status": "stale_draft_fingerprint"}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        # Do not echo untrusted file contents, exception messages or notes.
        return {"status": "invalid_draft"}

    packet = tasks / path.name
    if not packet.exists():
        return {"status": "missing_task"}
    try:
        task = _read(packet)
        if (type(task["youversionId"]) is not int or task["youversionId"] != bid
                or task["profileId"] != draft["id"]
                or any(task[k] != draft[k] for k in ("language", "baseScheme", "fingerprint"))):
            return {"status": "task_identity_mismatch"}
        expected = prefilter_structure(
            {"maxVerses": observed, "bridges": draft["bridges"],
             "skippedVerses": [row["ref"] for row in draft["omissions"]]},
            {"id": draft["baseScheme"], "maxVerses": scheme_maxima(draft["baseScheme"])},
        )
        if task["prefilter"] != expected:
            return {"status": "stale_prefilter"}
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {"status": "invalid_task"}

    result = compare(profile, observed)
    result["draftBaseScheme"] = draft["baseScheme"]
    # Index-only refreshes do not probe printed markers. Absence in a draft
    # is never evidence for deleting a curated bridge or omission.
    result["newBridges"] = sorted(set(draft["bridges"]) - set(profile.get("bridges", [])))
    markers = ("ref", "reason", "inFootnote", "fallbackAnchor")
    prior = {tuple(o.get(k) for k in markers) for o in profile.get("omissions", [])}
    result["newOrChangedOmissions"] = sorted(
        o["ref"] for o in draft["omissions"] if tuple(o.get(k) for k in markers) not in prior
    )
    if (result["bridgeConflicts"] or result["decisionConflicts"]
            or result["newBridges"] or result["newOrChangedOmissions"]):
        status = "review_decisions"
    elif (result["registryOnlyBooks"] or result["observedOnlyBooks"]
          or draft["baseScheme"] != profile["baseScheme"]):
        status = "review_canon_or_base"
    elif result["registryMatchesAdjusted"] and result["recordedMatchesObserved"]:
        status = "review_terminal_bridges"
    elif result["registryMatchesAdjusted"]:
        status = "review_recorded_fingerprint"
    elif result["recordedMatchesObserved"] or result["recordedMatchesAdjusted"]:
        status = "review_chapter_bounds"
    else:
        status = "review_unexplained_drift"
    return {"status": status, **result}


def report(profiles_dir, ledger, drafts, tasks):
    profiles = [p for _, p in _load_validated_profiles(profiles_dir)]
    if not profiles:
        raise ValueError("No registered YVP profiles")
    bases = {sid: scheme_maxima(sid) for sid in {p["baseScheme"] for p in profiles}}
    drift = discrepancies(profiles, bases)
    errors = check_baseline(drift, _read(ledger))
    if errors:
        raise ValueError("; ".join(errors))

    candidates = defaultdict(list)
    for path in sorted(drafts.glob("yvp-*.json")):
        match = re.fullmatch(r"yvp-([0-9]+)-.+", path.stem)
        if match:
            candidates[int(match[1])].append(path)
    items = []
    for profile in profiles:
        pid = profile["id"]
        if pid not in drift:
            continue
        bid = edition_id(profile)
        paths = candidates[bid]
        item = {
            "profile": pid, "youversionId": bid, "baseScheme": profile["baseScheme"],
            **drift[pid],
            "curatedCounts": {k: len(profile.get(k, []))
                              for k in ("bridges", "omissions", "mappingOverrides", "unmapped")},
            "drafts": [path.name for path in paths],
        }
        if not paths:
            item["status"] = "missing_draft"
        elif len(paths) > 1:
            item["status"] = "ambiguous_drafts"
        else:
            item.update(_refresh(profile, paths[0], tasks))
        items.append(item)
    return {"profileCount": len(profiles), "discrepancyCount": len(items),
            "statusCounts": dict(sorted(Counter(row["status"] for row in items).items())),
            "items": items}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profiles-dir", type=Path, default=ROOT / "registry/profiles")
    parser.add_argument("--ledger", type=Path, default=ROOT / "data/yvp/index-discrepancies.json")
    parser.add_argument("--drafts-dir", type=Path, help="Default: .cache/yvp/drafts")
    parser.add_argument("--tasks-dir", type=Path, help="Default: tasks beside the drafts directory")
    args = parser.parse_args(argv)
    for directory in (args.drafts_dir, args.tasks_dir):
        if directory is not None and not directory.is_dir():
            parser.error(f"Expected a directory: {directory}")
    drafts = args.drafts_dir or ROOT / ".cache/yvp/drafts"
    tasks = args.tasks_dir or drafts.parent / "tasks"
    try:
        print(json.dumps(report(args.profiles_dir, args.ledger, drafts, tasks), indent=2))
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        parser.exit(1, f"Index reconciliation failed: {exc}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
