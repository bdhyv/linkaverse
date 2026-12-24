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

import os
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
from yvp import marker_exceptions
from profile_coordinates import validate_coordinates
from schema_checks import Schema, read_json

SCHEMAS = {
    "data/compiled/schemes": ("versification-scheme", "*.json"),
    "data/patches": ("scheme-patch", "*/*.json"),
    "data/disputes": ("dispute", "*/*.json"),
    "registry/profiles": ("translation-profile", "*.json"),
    "conformance/v1": ("conformance-suite", "*.json"),
}
FORBIDDEN_TEXT_KEYS = {"text", "verseText", "content", "usfm", "usx", "html"}


def json_sources(root: Path):
    """Include new files before staging, without opening caches or nested checkouts."""
    ignored = {".cache", ".git", ".venv", ".build", ".gradle", ".swiftpm", ".kotlin",
               "node_modules", "dist", "target", "coverage"}
    for directory, dirs, files in os.walk(root):
        path = Path(directory)
        if path != root and (".git" in files or ".git" in dirs):
            dirs.clear()
            continue
        dirs[:] = sorted(d for d in dirs if d not in ignored and path / d not in
                         {root / "data/raw", root / "packages/kotlin/build", root / ".claude/worktrees"})
        for name in sorted(files):
            if name.endswith(".json") and path / name != root / "web/bundle.compact.json":
                yield path / name


def check_schemas(root: Path, parsed: dict, errors: list[str]) -> int:
    schemas = {}
    for name in [v[0] for v in SCHEMAS.values()] + ["resolution-result"]:
        path = root / "spec/schemas" / f"{name}.schema.json"
        try:
            schemas[name] = Schema(parsed[path], schemas.values())
        except (ValueError, KeyError) as exc:
            errors.append(f"{path.relative_to(root)}: invalid or missing schema ({exc})")
            return 0
    count = 0
    for directory, (name, pattern) in SCHEMAS.items():
        folder = root / directory
        for path, data in parsed.items():
            if folder not in path.parents:
                continue
            rel = path.relative_to(root)
            local = path.relative_to(folder)
            if len(local.parts) != len(Path(pattern).parts) or not local.match(pattern):
                errors.append(f"{rel}: expected {directory}/{pattern}")
                continue
            count += 1
            errors.extend(f"{rel}: {msg}" for msg in schemas[name].errors(data))
    return count


def check_cases(suites: dict, identifiers: set[str], errors: list[str]) -> None:
    seen = {}
    for path, suite in suites.items():
        for case in suite["cases"]:
            cid = case["id"]
            where = f"{path} ({cid})"
            if cid in seen:
                errors.append(f"{where}: duplicate case ID (first in {seen[cid]})")
            seen[cid] = path
            for side in ("source", "target"):
                if case[side] not in identifiers:
                    errors.append(f"{where}: unknown {side} {case[side]!r}")
            exp = case["expected"]
            empty = exp["status"] in {"absent_canon", "absent_textual_variant", "unmapped"}
            if empty == bool(exp["targets"]):
                errors.append(f"{where}: targets inconsistent with {exp['status']}")
            if "fallback" in exp and "fallbackRef" in exp and exp["fallback"]["ref"] != exp["fallbackRef"]:
                errors.append(f"{where}: conflicting fallback assertions")
    if not seen:
        errors.append("No conformance cases found")


def check_summary(data: dict, path: Path, errors: list[str]) -> None:
    summary = data.get("invariantSummary")
    if summary is None:
        return
    if summary["totalFindings"] != sum(summary["checks"].values()):
        errors.append(f"{path}: totalFindings does not match checks")
    if data["status"] != "resolved" and (not summary["totalFindings"] or not summary["sampleRefs"]):
        errors.append(f"{path}: unresolved summary requires findings and sample references")


def check_no_scripture_text(obj: object, path: Path, errors: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_TEXT_KEYS:
                errors.append(f"{path}: forbidden text key {k!r} (no Scripture text in repo)")
            check_no_scripture_text(v, path, errors)
    elif isinstance(obj, list):
        for item in obj:
            check_no_scripture_text(item, path, errors)


def report_failure(errors: list[str]) -> int:
    sys.stderr.write("Validation failed:\n" + "\n".join(f"  - {e}" for e in errors) + "\n")
    return 1


def main() -> int:
    errors: list[str] = []

    # Shape checks must succeed before passing data to semantic validators.
    parsed = {}
    for p in json_sources(REPO_ROOT):
        rel = p.relative_to(REPO_ROOT)
        try:
            parsed[p] = read_json(p)
        except (OSError, ValueError) as exc:
            errors.append(f"{rel}: invalid JSON ({exc})")
            continue
        if rel.parts[0] in {"registry", "data", "conformance"} or rel == Path("web/bundle.json"):
            check_no_scripture_text(parsed[p], rel, errors)
    checked = check_schemas(REPO_ROOT, parsed, errors)
    if errors:
        return report_failure(errors)

    def documents(directory):
        return {p.relative_to(REPO_ROOT): data for p, data in parsed.items()
                if REPO_ROOT / directory in p.parents}

    schemes = documents("data/compiled/schemes")
    bases = {p.stem: data["maxVerses"] for p, data in schemes.items()}
    for rel, data in documents("data/patches").items():
        if data["scheme"] != rel.parent.name or data["scheme"] not in bases:
            errors.append(f"{rel}: unknown or misplaced scheme {data['scheme']!r}")

    for rel, data in schemes.items():
        if data["id"] != rel.stem:
            errors.append(f"{rel}: scheme id {data['id']!r} != filename stem {rel.stem!r}")
        for ref, labels in data.get("partialVerses", {}).items():
            if "-" in labels[1:] or len(set(labels)) != len(labels):
                errors.append(f"{rel}: invalid part order or repeated label at {ref}")

    # 4. Validate translation profiles against their actual chapter limits.
    profiles = documents("registry/profiles")
    editions = []
    for rel, data in profiles.items():
        if data["id"] != rel.stem:
            errors.append(f"{rel}: profile id {data['id']!r} != filename stem {rel.stem!r}")
        if rel.stem in bases:
            errors.append(f"{rel}: profile shadows a scheme id")
        if rel.stem.startswith("yvp-"):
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

    baseline = REPO_ROOT / "data/yvp/index-discrepancies.json"
    try:
        errors.extend(check_baseline(discrepancies(editions, bases), parsed.get(baseline)))
        by_id = {edition["id"]: edition for edition in editions}
        marker_exceptions.load(REPO_ROOT, by_id, lambda p: reconstruct_profile_max_verses(p, bases[p["baseScheme"]]))
    except (KeyError, ValueError, TypeError, IndexError, OSError) as exc:
        errors.append(f"YVP index audit: {exc}")

    # 5. Validate conformance suites
    check_cases(documents("conformance/v1"), set(bases) | {p.stem for p in profiles}, errors)

    # 6. Validate scholarly disputes registry, policy, and rendered docs/DISPUTES.md
    for rel, data in documents("data/disputes").items():
        check_summary(data, rel, errors)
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
        return report_failure(errors)

    print(f"Parsed {len(parsed)} JSON files; validated {checked} structural documents against schemas.")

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
