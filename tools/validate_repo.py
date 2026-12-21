#!/usr/bin/env python3
"""Repository gatekeeper for Linkaverse (humans, agents, and CI).

Validates:
1. All committed JSON files parse cleanly.
2. Patch files conform to required fields and valid rule kinds.
3. Compiled schemes conform to required schema fields.
4. Translation profiles have valid bounds, no new YVP index discrepancies and no Scripture text.
5. Conformance suite files conform to allowed categories and statuses.
6. Scholarly dispute files, dispute policy, and rendered docs/DISPUTES.md are valid.
7. Verified chapter records have unique edition coordinates and a local audit.
8. Python reference resolver unit tests and conformance vectors pass 100%.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "tools"))

from disputes import validate_disputes_dir
from swarm.triage import review_index
from yvp.bridge_bounds import reconstruct_profile_max_verses, terminal_extensions
from yvp.index_audit import check_baseline, discrepancies
from profile_coordinates import VALID_RULE_KINDS, validate_coordinates

VALID_UNMAPPED_REASONS = {"recension_divergence", "unverified_structural_delta", "editorial_reordering"}
VALID_UNMAPPED_SIDES = {"both", "source", "parent"}
UNMAPPED_REF_RE = __import__("re").compile(
    r"^[A-Z0-9]{3}( [0-9]+(:[0-9]+([a-z]+)?(-([0-9]+:)?[0-9]+([a-z]+)?)?)?)?$"
)
VALID_STATUSES = {
    "exact",
    "renumbered",
    "split",
    "merged",
    "partial",
    "absent_textual_variant",
    "absent_canon",
    "unmapped",
}
VALID_CATEGORIES = {
    "psalm_superscription",
    "psalm_numbering",
    "chapter_boundary",
    "split_merge",
    "subverse",
    "textual_variant",
    "canon_deuterocanon",
    "verse_bridge",
    "range_mapping",
    "round_trip",
}
FORBIDDEN_TEXT_KEYS = {"text", "verseText", "content", "usfm", "usx", "html"}


def check_unmapped_list(entries: object, path: Path, errors: list[str]) -> None:
    if not isinstance(entries, list):
        errors.append(f"{path}: 'unmapped' must be an array")
        return
    for idx, entry in enumerate(entries):
        if not isinstance(entry, dict):
            errors.append(f"{path}: unmapped[{idx}] must be an object")
            continue
        ref = entry.get("ref")
        if not isinstance(ref, str) or not UNMAPPED_REF_RE.fullmatch(ref):
            errors.append(f"{path}: unmapped[{idx}] invalid ref {ref!r}")
        side = entry.get("side", "both")
        if side not in VALID_UNMAPPED_SIDES:
            errors.append(f"{path}: unmapped[{idx}] invalid side {side!r}")
        if entry.get("reason") not in VALID_UNMAPPED_REASONS:
            errors.append(f"{path}: unmapped[{idx}] invalid reason {entry.get('reason')!r}")


def check_no_scripture_text(obj: object, path: Path, errors: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_TEXT_KEYS:
                errors.append(f"{path}: forbidden text key {k!r} (no Scripture text in repo)")
            check_no_scripture_text(v, path, errors)
    elif isinstance(obj, list):
        for item in obj:
            check_no_scripture_text(item, path, errors)


def main() -> int:
    errors: list[str] = []

    # 1. All committed JSON files parse cleanly
    json_files = [
        p
        for p in sorted(REPO_ROOT.rglob("*.json"))
        if ".cache" not in p.parts and "node_modules" not in p.parts
    ]
    parsed: dict[Path, object] = {}
    for p in json_files:
        try:
            parsed[p] = json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{p.relative_to(REPO_ROOT)}: invalid JSON ({exc})")

    # 2. Validate patches
    for p in sorted((REPO_ROOT / "data/patches").glob("*/*.json")):
        data = parsed.get(p)
        if not isinstance(data, dict):
            continue
        rel = p.relative_to(REPO_ROOT)
        for req in ("schemaVersion", "scheme", "topic", "tier", "sources", "remove", "add"):
            if req not in data:
                errors.append(f"{rel}: missing required key {req!r}")
        if data.get("scheme") != p.parent.name:
            errors.append(f"{rel}: scheme {data.get('scheme')!r} != directory {p.parent.name!r}")
        for idx, rule in enumerate(data.get("add", [])):
            if rule.get("kind") not in VALID_RULE_KINDS:
                errors.append(f"{rel}: add[{idx}] invalid kind {rule.get('kind')!r}")
        if "unmapped" in data:
            check_unmapped_list(data["unmapped"], rel, errors)
        check_no_scripture_text(data, rel, errors)

    # 3. Validate compiled schemes
    for p in sorted((REPO_ROOT / "data/compiled/schemes").glob("*.json")):
        data = parsed.get(p)
        if not isinstance(data, dict):
            continue
        rel = p.relative_to(REPO_ROOT)
        for req in ("schemaVersion", "id", "name", "basedOn", "maxVerses", "mappings"):
            if req not in data:
                errors.append(f"{rel}: missing required key {req!r}")
        if "unmapped" in data:
            check_unmapped_list(data["unmapped"], rel, errors)
        check_no_scripture_text(data, rel, errors)

    # 4. Validate translation profiles against their actual chapter limits.
    bases = {p.stem: data["maxVerses"] for p, data in parsed.items()
             if p.parent == REPO_ROOT / "data/compiled/schemes"
             and isinstance(data, dict) and "maxVerses" in data}
    editions = []
    for p in sorted((REPO_ROOT / "registry/profiles").glob("*.json")):
        data = parsed.get(p)
        if not isinstance(data, dict):
            errors.append(f"{p.name}: expected a profile object")
            continue
        rel = p.relative_to(REPO_ROOT)
        for req in ("schemaVersion", "id", "abbreviation", "language", "baseScheme", "canon"):
            if req not in data:
                errors.append(f"{rel}: missing required key {req!r}")
        if data.get("id") != p.stem:
            errors.append(f"{rel}: profile id {data.get('id')!r} != filename stem {p.stem!r}")
        if p.stem.startswith("yvp-"):
            editions.append(data)
        if not isinstance(data.get("baseScheme"), str) or data["baseScheme"] not in bases:
            errors.append(f"{rel}: unknown base scheme {data.get('baseScheme')!r}")
        else:
            try:
                base = bases[data["baseScheme"]]
                maxima = reconstruct_profile_max_verses(data, base)
                for (book, ch), end in terminal_extensions(data.get("bridges", []), maxima).items():
                    errors.append(f"{rel}: {book} {ch} bridge ends at {end}, "
                                  f"past chapter maximum {maxima[book][ch - 1]}")
                validate_coordinates(data, maxima, base)
            except (ValueError, TypeError, AttributeError) as exc:
                errors.append(f"{rel}: {exc}")
        if "unmapped" in data:
            check_unmapped_list(data["unmapped"], rel, errors)
        check_no_scripture_text(data, rel, errors)

    baseline = REPO_ROOT / "data/yvp/index-discrepancies.json"
    try:
        errors.extend(check_baseline(discrepancies(editions, bases), parsed.get(baseline)))
    except (KeyError, ValueError) as exc:
        errors.append(f"YVP index audit: {exc}")

    # 5. Validate conformance suites
    for p in sorted((REPO_ROOT / "conformance/v1").glob("*.json")):
        data = parsed.get(p)
        if not isinstance(data, dict):
            continue
        rel = p.relative_to(REPO_ROOT)
        for case in data.get("cases", []):
            cid = case.get("id", "<missing>")
            if case.get("category") not in VALID_CATEGORIES:
                errors.append(f"{rel} ({cid}): invalid category {case.get('category')!r}")
            exp = case.get("expected", {})
            if exp.get("status") not in VALID_STATUSES:
                errors.append(f"{rel} ({cid}): invalid expected status {exp.get('status')!r}")

    # 6. Validate scholarly disputes registry, policy, and rendered docs/DISPUTES.md
    errors.extend(validate_disputes_dir(REPO_ROOT, check_rendered=True))

    # 7. A changed signature reopens a chapter in triage. A broken ledger is an error.
    ledger = REPO_ROOT / "data/yvp/verified-chapters.json"
    try:
        reviews = review_index(parsed.get(ledger), REPO_ROOT)
        for pid in sorted({key[0] for key in reviews}):
            if REPO_ROOT / "registry/profiles" / f"{pid}.json" not in parsed:
                errors.append(f"{ledger.name}: unknown profile {pid}")
    except ValueError as exc:
        errors.append(f"{ledger.name}: {exc}")

    if errors:
        sys.stderr.write("Validation failed:\n" + "\n".join(f"  - {e}" for e in errors) + "\n")
        return 1

    print(f"JSON & schema checks passed ({len(json_files)} JSON files).")

    # 8. Run Python unit tests and conformance suite
    env = {"PYTHONPATH": str(REPO_ROOT / "packages/python")}
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", str(REPO_ROOT / "packages/python/tests"), "-v"],
        env=env,
        cwd=REPO_ROOT,
    )
    if proc.returncode != 0:
        return proc.returncode

    proc_conf = subprocess.run(
        [sys.executable, "-m", "linkaverse", "conformance"],
        env=env,
        cwd=REPO_ROOT,
    )
    return proc_conf.returncode


if __name__ == "__main__":
    raise SystemExit(main())
