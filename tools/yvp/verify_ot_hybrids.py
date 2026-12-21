#!/usr/bin/env python3
"""Verify hybrid OT chapter-boundary groups on live YouVersion Platform profiles.

Many European, Asian, and historical Bibles combine Hebrew Psalm superscriptions
(`org`) with English OT chapter boundaries (`eng`) — or English Psalms (`eng`)
with Hebrew/Septuagint OT chapter boundaries (`org`). Because `extract_profile.py`
picks a single `baseScheme` by total chapter-count distance, hybrid profiles carry
`maxVerseOverrides` on the opposite-scheme OT chapter groups without explicit
`mappingOverrides`.

This tool:
  1. Partitions `data/compiled/schemes/eng.json` OT `mappings` into closed
     multi-chapter connected components (e.g. `GEN 31-32`, `EXO 7-8`, `LEV 5-6`,
     `NUM 16-17`, `1KI 4-5`, `1CH 5-6`, `NEH 3-4`, `EZK 20-21`, `DAN 3-4`,
     `HOS 1-2`, `JOL 2-4`, `JON 1-2`, `MAL 3-4`). Single-chapter groups (such as
     individual Psalms or `NEH 7`) are deliberately excluded because a split verse
     can mimic a +1 verse count without a superscription shift.
  2. Finds every YVP profile (`baseScheme` in `{"eng", "org"}`) whose effective
     chapter counts match the opposite scheme across every chapter in a closed
     multi-chapter group and do not yet have `mappingOverrides` for those chapters.
  3. Verifies each candidate chapter live via `GET /v1/bibles/{id}/passages/{book}.{ch}?format=html`
     in memory ONLY, confirming:
       - zero `ev` verse bridges in every chapter of the group,
       - exact contiguous verse markers `1..expected_max` in every non-zero chapter,
       - absent/404 confirmation for any zero-verse chapter (e.g. `JOL 4` or `MAL 4`).
  4. When `--apply` is passed, writes the exact compiled `eng <-> org` rules into
     `mappingOverrides` (never persisting a single word of Scripture text).
"""

from __future__ import annotations

import argparse
import collections
import concurrent.futures
import json
import os
import sys
import urllib.error
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "tools" / "yvp"))

from bridge_bounds import reconstruct_profile_max_verses
from extract_profile import api_get  # noqa: E402
from passage_markers import parse_chapter_markers
from profile_coordinates import validate_coordinates

NT_BOOKS = {
    "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
    "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
    "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
}
DEUTERO_SKIP_BOOKS = {"BAR", "DAG", "ESG", "S3Y", "LJE", "SUS", "BEL"}


def chapters_in_ref(ref: str) -> tuple[str, set[int]]:
    book, rest = ref.split(" ", 1)
    chs: set[int] = set()
    for part in rest.split("-"):
        if ":" in part:
            chs.add(int(part.split(":", 1)[0]))
    return book, chs


def invert_rule(rule: dict[str, Any]) -> dict[str, Any]:
    """Invert a compiled `eng -> org` rule to `org -> eng`."""
    kind = rule["kind"]
    if kind == "split":
        inv_kind = "merge"
    elif kind == "merge":
        inv_kind = "split"
    else:
        inv_kind = kind
    return {
        "source": rule["target"],
        "target": rule["source"],
        "kind": inv_kind,
    }


def extract_ot_boundary_groups(
    eng_scheme: dict[str, Any],
    org_scheme: dict[str, Any],
) -> list[dict[str, Any]]:
    """Return closed multi-chapter OT eng<->org boundary groups."""
    by_book: dict[str, list[dict[str, Any]]] = collections.defaultdict(list)
    for mapping in eng_scheme["mappings"]:
        book = mapping["source"].split(" ", 1)[0]
        if book in NT_BOOKS or book in DEUTERO_SKIP_BOOKS or book == "PSA":
            continue
        by_book[book].append(mapping)

    groups: list[dict[str, Any]] = []
    for book, rules in sorted(by_book.items()):
        parent: dict[int, int] = {}

        def find(x: int) -> int:
            while parent.get(x, x) != x:
                parent[x] = parent.get(parent[x], parent[x])
                x = parent[x]
            return x

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[ra] = rb

        rule_chs: list[tuple[dict[str, Any], set[int]]] = []
        for rule in rules:
            _, cs1 = chapters_in_ref(rule["source"])
            _, cs2 = chapters_in_ref(rule["target"])
            cs = cs1 | cs2
            for c in cs:
                parent.setdefault(c, c)
            it = iter(cs)
            first = next(it)
            for c in it:
                union(first, c)
            rule_chs.append((rule, cs))

        comp_rules: dict[int, list[dict[str, Any]]] = collections.defaultdict(list)
        comp_chs: dict[int, set[int]] = collections.defaultdict(set)
        for rule, cs in rule_chs:
            root = find(next(iter(cs)))
            comp_rules[root].append(rule)
            comp_chs[root].update(cs)

        eng_arr = eng_scheme["maxVerses"].get(book, [])
        org_arr = org_scheme["maxVerses"].get(book, [])
        for root in sorted(comp_chs):
            chs = sorted(comp_chs[root])
            if len(chs) < 2:
                continue
            eng_vec = [eng_arr[c - 1] if c - 1 < len(eng_arr) else 0 for c in chs]
            org_vec = [org_arr[c - 1] if c - 1 < len(org_arr) else 0 for c in chs]
            if eng_vec != org_vec:
                groups.append(
                    {
                        "book": book,
                        "chapters": chs,
                        "eng_counts": eng_vec,
                        "org_counts": org_vec,
                        "eng_to_org_rules": comp_rules[root],
                    }
                )
    return groups


def find_candidates_for_profile(
    profile: dict[str, Any],
    groups: list[dict[str, Any]],
    eng_scheme: dict[str, Any],
    org_scheme: dict[str, Any],
) -> list[dict[str, Any]]:
    """Find closed OT boundary groups where profile counts match the opposite scheme."""
    base = profile.get("baseScheme")
    if base not in ("eng", "org"):
        return []
    canon = profile.get("canon") or {}
    if canon.get("type") == "nt_only":
        return []
    canon_books = set(canon["books"]) if canon.get("books") else None

    existing_chs: set[tuple[str, int]] = set()
    for mo in profile.get("mappingOverrides") or []:
        b1, cs1 = chapters_in_ref(mo["source"])
        b2, cs2 = chapters_in_ref(mo["target"])
        for c in cs1:
            existing_chs.add((b1, c))
        for c in cs2:
            existing_chs.add((b2, c))

    base_mv = eng_scheme["maxVerses"] if base == "eng" else org_scheme["maxVerses"]
    mv_ovr = profile.get("maxVerseOverrides") or {}

    matched: list[dict[str, Any]] = []
    for group in groups:
        book = group["book"]
        chs = group["chapters"]
        if canon_books is not None and book not in canon_books:
            continue
        if any((book, c) in existing_chs for c in chs):
            continue
        base_arr = base_mv.get(book, [])
        b_ovr = mv_ovr.get(book, {})
        prof_vec = [
            b_ovr[str(c)] if str(c) in b_ovr else (base_arr[c - 1] if c - 1 < len(base_arr) else 0)
            for c in chs
        ]
        opp_vec = group["org_counts"] if base == "eng" else group["eng_counts"]
        if prof_vec == opp_vec:
            matched.append(group)
    return matched


def verify_chapter_markers(
    bible_id: int,
    book: str,
    chapter: int,
    expected_max: int,
    app_key: str,
) -> tuple[bool, str]:
    """Verify live HTML markers for one chapter match expected_max with zero bridges."""
    ref = f"{book}.{chapter}"
    try:
        payload = api_get(f"/v1/bibles/{bible_id}/passages/{ref}?format=html", app_key)
    except urllib.error.HTTPError as exc:
        if expected_max == 0 and exc.code == 404:
            return True, "absent_confirmed"
        return False, f"http_{exc.code}"
    except Exception as exc:  # noqa: BLE001
        return False, f"error:{type(exc).__name__}"

    if not isinstance(payload, dict) or not isinstance(payload.get("content"), str):
        return False, "missing_content"
    if expected_max == 0:
        if not payload["content"].strip():
            return True, "empty_confirmed"
        return False, "unexpected_content"
    try:
        present, bracketed, bridges = parse_chapter_markers(payload["content"])
    except ValueError:
        return False, "invalid_markers"
    if bracketed:
        return False, "bracketed_markers"
    if bridges:
        return False, f"has_bridges({','.join(bridges[:4])})"
    expected_set = set(range(1, expected_max + 1))
    if present != expected_set:
        missing = sorted(expected_set - present)
        extra = sorted(present - expected_set)
        return False, f"marker_mismatch(missing={missing[:4]},extra={extra[:4]})"
    return True, f"ok(1..{expected_max})"


def build_override_rules(
    group: dict[str, Any],
    base_scheme: str,
) -> list[dict[str, Any]]:
    """Build profile mappingOverrides for a verified closed OT boundary group."""
    book = group["book"]
    chs_label = "-".join(str(c) for c in group["chapters"])
    opp_scheme = "org" if base_scheme == "eng" else "eng"
    out: list[dict[str, Any]] = []
    seen_sources: set[str] = set()
    for raw_rule in group["eng_to_org_rules"]:
        rule = (
            {
                "source": raw_rule["source"],
                "target": raw_rule["target"],
                "kind": raw_rule["kind"],
            }
            if base_scheme == "org"
            else invert_rule(raw_rule)
        )
        if rule["source"] in seen_sources:
            continue
        seen_sources.add(rule["source"])
        rule["note"] = (
            f"Live HTML-marker verified OT hybrid boundary ({book} {chs_label}): "
            f"exact contiguous verse counts match {opp_scheme} with zero bridges."
        )
        out.append(rule)
    return out


def verify_profile_groups(
    profile_path: Path,
    groups: list[dict[str, Any]],
    eng_scheme: dict[str, Any],
    org_scheme: dict[str, Any],
    app_key: str,
) -> dict[str, Any]:
    """Verify all candidate OT boundary groups for one profile."""
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    cands = find_candidates_for_profile(profile, groups, eng_scheme, org_scheme)
    if not cands:
        return {
            "id": profile["id"],
            "path": str(profile_path),
            "baseScheme": profile.get("baseScheme"),
            "candidates": 0,
            "verified": [],
            "rejected": [],
            "new_rules": [],
        }

    bible_id = int(profile["externalIds"]["youversion"])
    base = profile["baseScheme"]
    parent = (eng_scheme if base == "eng" else org_scheme)["maxVerses"]
    source = reconstruct_profile_max_verses(profile, parent)
    verified: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    new_rules: list[dict[str, Any]] = []

    for group in cands:
        book = group["book"]
        chs = group["chapters"]
        expected_counts = group["org_counts"] if base == "eng" else group["eng_counts"]
        reasons: list[str] = []
        all_ok = True
        for ch, exp in zip(chs, expected_counts):
            ok, reason = verify_chapter_markers(bible_id, book, ch, exp, app_key)
            reasons.append(f"{book}.{ch}:{reason}")
            if not ok:
                all_ok = False
                break
        label = f"{book} {'-'.join(str(c) for c in chs)}"
        if all_ok:
            rules = build_override_rules(group, base)
            proposed = [*profile.get("mappingOverrides", []), *new_rules, *rules]
            try:
                validate_coordinates({**profile, "mappingOverrides": proposed}, source, parent)
            except ValueError:
                rejected.append({"group": label, "checks": [*reasons, "coordinate_conflict"]})
                continue
            verified.append({"group": label, "checks": reasons, "rulesAdded": len(rules)})
            new_rules.extend(rules)
        else:
            rejected.append({"group": label, "checks": reasons})

    return {
        "id": profile["id"],
        "language": profile.get("language", ""),
        "path": str(profile_path),
        "baseScheme": base,
        "candidates": len(cands),
        "verified": verified,
        "rejected": rejected,
        "new_rules": new_rules,
    }


def write_audit_markdown(results: list[dict[str, Any]], out_path: Path) -> None:
    touched = [r for r in results if r["candidates"] > 0]
    total_verified_groups = sum(len(r["verified"]) for r in touched)
    total_rejected_groups = sum(len(r["rejected"]) for r in touched)
    total_rules = sum(len(r["new_rules"]) for r in touched)
    updated_profiles = sum(1 for r in touched if r["verified"])

    lines = [
        "# YouVersion Platform OT hybrid boundary verification",
        "",
        "Live HTML-marker verification of closed multi-chapter Old Testament boundary groups across all extracted YouVersion Platform profiles (`tools/yvp/verify_ot_hybrids.py`).",
        "",
        "## Summary",
        "",
        f"- Candidate profiles scanned: **{len(touched)}**",
        f"- Profiles with verified OT `mappingOverrides` proposals: **{updated_profiles}**",
        f"- Multi-chapter OT boundary groups verified live (contiguous `1..N`, zero `ev` bridges): **{total_verified_groups}**",
        f"- Candidate groups rejected (bridges, gaps, or HTTP errors): **{total_rejected_groups}**",
        f"- Total `mappingOverrides` rules proposed: **{total_rules}**",
        "- Zero Scripture text persisted; verification inspects only `<span class=\"yv-v\">` structural markers in memory.",
        "",
        "## Verified profiles",
        "",
        "| Profile | Lang | Base | Verified groups | Rules proposed | Rejected |",
        "| --- | --- | --- | ---: | ---: | ---: |",
    ]
    for r in sorted(touched, key=lambda x: (-len(x["verified"]), x["id"])):
        lines.append(
            f"| `{r['id']}` | `{r.get('language', '')}` | `{r['baseScheme']}` | "
            f"{len(r['verified'])} | {len(r['new_rules'])} | {len(r['rejected'])} |"
        )

    rejected_rows = [
        (r["id"], rej["group"], "; ".join(rej["checks"]))
        for r in touched
        for rej in r["rejected"]
    ]
    if rejected_rows:
        lines.extend(
            [
                "",
                "## Rejected candidate groups (kept unmapped for manual review)",
                "",
                "| Profile | Group | Diagnostic |",
                "| --- | --- | --- |",
            ]
        )
        for pid, grp, diag in sorted(rejected_rows):
            lines.append(f"| `{pid}` | `{grp}` | `{diag}` |")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Write verified mappingOverrides back to profile JSONs.")
    parser.add_argument("--workers", type=int, default=12, help="Concurrent profile verification workers.")
    parser.add_argument("--limit", type=int, default=0, help="Optional cap on candidate profiles to process.")
    parser.add_argument(
        "--report",
        type=Path,
        default=REPO_ROOT / "docs" / "audits" / "yvp-ot-hybrid-verification.md",
        help="Markdown audit report path.",
    )
    args = parser.parse_args(argv)

    app_key = os.environ.get("YVP_APP_KEY", "").strip()
    if not app_key:
        print("Error: set YVP_APP_KEY in the environment.", file=sys.stderr)
        return 1

    eng_scheme = json.loads((REPO_ROOT / "data" / "compiled" / "schemes" / "eng.json").read_text(encoding="utf-8"))
    org_scheme = json.loads((REPO_ROOT / "data" / "compiled" / "schemes" / "org.json").read_text(encoding="utf-8"))
    groups = extract_ot_boundary_groups(eng_scheme, org_scheme)

    profile_paths = sorted((REPO_ROOT / "registry" / "profiles").glob("yvp-*.json"))
    candidate_paths: list[Path] = []
    for path in profile_paths:
        prof = json.loads(path.read_text(encoding="utf-8"))
        if find_candidates_for_profile(prof, groups, eng_scheme, org_scheme):
            candidate_paths.append(path)

    if args.limit > 0:
        candidate_paths = candidate_paths[: args.limit]

    print(f"Found {len(groups)} multi-chapter OT boundary groups; scanning {len(candidate_paths)} candidate profiles with {args.workers} workers...")

    results: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        futs = [
            pool.submit(verify_profile_groups, p, groups, eng_scheme, org_scheme, app_key)
            for p in candidate_paths
        ]
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
            print(
                f"  {res['id']:24s} verified={len(res['verified']):2d} "
                f"rejected={len(res['rejected']):2d} rules=+{len(res['new_rules']):2d}",
                flush=True,
            )

    if args.apply:
        applied_profiles = 0
        applied_rules = 0
        for res in results:
            if not res["new_rules"]:
                continue
            path = Path(res["path"])
            prof = json.loads(path.read_text(encoding="utf-8"))
            existing = list(prof.get("mappingOverrides") or [])
            seen_sources = {r["source"] for r in existing}
            added = [r for r in res["new_rules"] if r["source"] not in seen_sources]
            if not added:
                continue
            existing.extend(added)
            prof["mappingOverrides"] = existing
            parent = (eng_scheme if prof["baseScheme"] == "eng" else org_scheme)["maxVerses"]
            validate_coordinates(prof, reconstruct_profile_max_verses(prof, parent), parent)
            path.write_text(json.dumps(prof, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            applied_profiles += 1
            applied_rules += len(added)
        print(f"Applied {applied_rules} verified OT mappingOverrides across {applied_profiles} profiles.")

    write_audit_markdown(results, args.report)
    print(f"Wrote audit report to {args.report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
