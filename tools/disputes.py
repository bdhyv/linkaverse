#!/usr/bin/env python3
"""Enumerate, seed, validate, and render Linkaverse scholarly disputes.

Zero external dependencies (Python 3.9+ stdlib only).

Subcommands:
  list             List disputes in table or JSON format.
  seed-invariants  Seed or refresh base-scheme disputes from check_invariants.py JSONL output.
  render           Deterministically generate docs/DISPUTES.md from data/disputes/*/*.json.
  check            Validate all dispute files, append-only history, and docs/DISPUTES.md freshness.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DISPUTES_DIR = REPO_ROOT / "data/disputes"
POLICY_PATH = REPO_ROOT / "spec/dispute-policy.json"
RENDERED_DOC = REPO_ROOT / "docs/DISPUTES.md"

VALID_SCOPES = {"edition_chapter", "base_scheme", "cross_edition"}
VALID_CATEGORIES = {
    "clause_boundary",
    "acclamation_or_heading",
    "subverse_split",
    "upstream_bug_vs_transposition",
    "canon_alignment",
    "edition_policy",
}
VALID_STATUSES = {"open", "resolved", "wontfix_intentional", "superseded"}
STATUS_TO_DECISION = {
    "open": "dispute",
    "resolved": "resolved",
    "wontfix_intentional": "wontfix_intentional",
    "superseded": "superseded",
}
VALID_POLICY_CLASSES = {
    "class_a_multi_witness",
    "class_b_alignment_backed",
    "class_c_interpretive",
}
VALID_OUTCOMES = {"candidate", "accepted", "rejected"}
VALID_WITNESS_KINDS = {
    "yvp_edition",
    "ebible",
    "macula",
    "tvtms",
    "paratext_vrs",
    "copenhagen_alliance",
    "audit_doc",
    "other",
}
VALID_EVENTS = {
    "opened",
    "evidence_added",
    "proposal_submitted",
    "resolved",
    "wontfix_intentional",
    "challenged",
    "reopened",
    "superseded",
}
VALID_ACTOR_TYPES = {"human", "agent", "swarm", "deterministic_audit"}
VALID_RESOLUTION_ACTOR_TYPES = {"human", "agent", "swarm"}
VALID_EVIDENCE_TIERS = {
    "deterministic_check",
    "witness_verified",
    "alignment_backed",
    "swarm_adjudicated",
    "scholar_reviewed",
}
VALID_RULE_KINDS = {"renumber", "parallel_range", "split", "merge", "partial", "cross_book"}
FORBIDDEN_TEXT_KEYS = {"text", "verseText", "content", "usfm", "usx", "html"}
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*/[A-Za-z0-9][A-Za-z0-9_-]*$")
ALT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]*$")
BOOK_RE = re.compile(r"^[A-Z0-9]{3}$")
SHA256_RE = re.compile(r"^[a-f0-9]{64}$")

SCHEME_AUDIT_DOCS = {
    "rso": "docs/audits/rso-source-bounds.md",
    "ethiopian_custom": "docs/audits/ethiopian-custom-source-bounds.md",
}


def check_no_scripture_text(obj: object, label: str, errors: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_TEXT_KEYS:
                errors.append(f"{label}: forbidden text key {k!r} (no Scripture text in repo)")
            check_no_scripture_text(v, label, errors)
    elif isinstance(obj, list):
        for item in obj:
            check_no_scripture_text(item, label, errors)


def validate_rules_list(rules: Any, label: str, errors: list[str]) -> None:
    if not isinstance(rules, list):
        errors.append(f"{label}: rules must be an array")
        return
    for idx, rule in enumerate(rules):
        if not isinstance(rule, dict):
            errors.append(f"{label}[{idx}]: rule must be an object")
            continue
        for req in ("source", "target", "kind"):
            if not isinstance(rule.get(req), str) or not rule[req]:
                errors.append(f"{label}[{idx}]: missing or empty {req!r}")
        if rule.get("kind") not in VALID_RULE_KINDS:
            errors.append(f"{label}[{idx}]: invalid rule kind {rule.get('kind')!r}")


def validate_dispute_record(data: Any, expected_id: str, label: str, errors: list[str]) -> None:
    if not isinstance(data, dict):
        errors.append(f"{label}: root must be a JSON object")
        return

    check_no_scripture_text(data, label, errors)

    required = (
        "schemaVersion",
        "id",
        "scope",
        "category",
        "status",
        "decision",
        "policyClass",
        "question",
        "subject",
        "alternativesConsidered",
        "witnesses",
        "history",
    )
    for key in required:
        if key not in data:
            errors.append(f"{label}: missing required key {key!r}")

    if data.get("schemaVersion") != "1.0.0":
        errors.append(f"{label}: schemaVersion must be '1.0.0'")

    did = data.get("id")
    if not isinstance(did, str) or not ID_RE.fullmatch(did):
        errors.append(f"{label}: invalid id {did!r}")
    elif did != expected_id:
        errors.append(f"{label}: id {did!r} does not match path {expected_id!r}")

    scope = data.get("scope")
    if scope not in VALID_SCOPES:
        errors.append(f"{label}: invalid scope {scope!r}")

    if data.get("category") not in VALID_CATEGORIES:
        errors.append(f"{label}: invalid category {data.get('category')!r}")

    status = data.get("status")
    if status not in VALID_STATUSES:
        errors.append(f"{label}: invalid status {status!r}")
    else:
        expected_decision = STATUS_TO_DECISION[status]
        if data.get("decision") != expected_decision:
            errors.append(
                f"{label}: decision {data.get('decision')!r} must be {expected_decision!r} for status {status!r}"
            )

    if data.get("policyClass") not in VALID_POLICY_CLASSES:
        errors.append(f"{label}: invalid policyClass {data.get('policyClass')!r}")

    question = data.get("question")
    if not isinstance(question, str) or len(question.strip()) < 10:
        errors.append(f"{label}: question must be a plain-English string (>= 10 chars)")

    subject = data.get("subject")
    if not isinstance(subject, dict) or not isinstance(subject.get("target"), str) or not subject["target"]:
        errors.append(f"{label}: subject.target must be a non-empty string")
    else:
        if "book" in subject and (not isinstance(subject["book"], str) or not BOOK_RE.fullmatch(subject["book"])):
            errors.append(f"{label}: invalid subject.book {subject.get('book')!r}")
        if "chapter" in subject and (not isinstance(subject["chapter"], int) or subject["chapter"] < 1):
            errors.append(f"{label}: invalid subject.chapter {subject.get('chapter')!r}")

    # Validate alternativesConsidered
    alts = data.get("alternativesConsidered")
    alt_ids: set[str] = set()
    accepted_alt_ids: list[str] = []
    if not isinstance(alts, list) or len(alts) < 2:
        errors.append(f"{label}: alternativesConsidered must contain at least 2 entries")
    else:
        for idx, alt in enumerate(alts):
            if not isinstance(alt, dict):
                errors.append(f"{label}: alternativesConsidered[{idx}] must be an object")
                continue
            aid = alt.get("id")
            if not isinstance(aid, str) or not ALT_ID_RE.fullmatch(aid):
                errors.append(f"{label}: alternativesConsidered[{idx}] invalid id {aid!r}")
            elif aid in alt_ids:
                errors.append(f"{label}: duplicate alternative id {aid!r}")
            else:
                alt_ids.add(aid)
            for req in ("label", "summary"):
                if not isinstance(alt.get(req), str) or not alt[req].strip():
                    errors.append(f"{label}: alternativesConsidered[{idx}] missing {req!r}")
            outcome = alt.get("outcome")
            if outcome not in VALID_OUTCOMES:
                errors.append(f"{label}: alternativesConsidered[{idx}] invalid outcome {outcome!r}")
            elif outcome == "accepted" and isinstance(aid, str):
                accepted_alt_ids.append(aid)
            if "rules" in alt:
                validate_rules_list(alt["rules"], f"{label}: alternativesConsidered[{idx}].rules", errors)

    # Validate witnesses
    witnesses = data.get("witnesses")
    if not isinstance(witnesses, list) or len(witnesses) < 1:
        errors.append(f"{label}: witnesses must be a non-empty array")
    else:
        for idx, w in enumerate(witnesses):
            if not isinstance(w, dict):
                errors.append(f"{label}: witnesses[{idx}] must be an object")
                continue
            if not isinstance(w.get("id"), str) or not w["id"].strip():
                errors.append(f"{label}: witnesses[{idx}] missing id")
            if w.get("kind") not in VALID_WITNESS_KINDS:
                errors.append(f"{label}: witnesses[{idx}] invalid kind {w.get('kind')!r}")
            if "packetSha256" in w and (
                not isinstance(w["packetSha256"], str) or not SHA256_RE.fullmatch(w["packetSha256"])
            ):
                errors.append(f"{label}: witnesses[{idx}] invalid packetSha256")

    # Validate append-only history
    history = data.get("history")
    if not isinstance(history, list) or len(history) < 1:
        errors.append(f"{label}: history must be a non-empty array")
    else:
        prev_date = ""
        for idx, entry in enumerate(history):
            if not isinstance(entry, dict):
                errors.append(f"{label}: history[{idx}] must be an object")
                continue
            expected_seq = idx + 1
            if entry.get("seq") != expected_seq:
                errors.append(f"{label}: history[{idx}].seq must be {expected_seq}, got {entry.get('seq')!r}")
            dval = entry.get("date")
            if not isinstance(dval, str) or not DATE_RE.fullmatch(dval):
                errors.append(f"{label}: history[{idx}].date must be YYYY-MM-DD")
            elif prev_date and dval < prev_date:
                errors.append(f"{label}: history[{idx}].date {dval} precedes previous date {prev_date}")
            else:
                prev_date = dval
            if entry.get("event") not in VALID_EVENTS:
                errors.append(f"{label}: history[{idx}].event invalid: {entry.get('event')!r}")
            if entry.get("actorType") not in VALID_ACTOR_TYPES:
                errors.append(f"{label}: history[{idx}].actorType invalid: {entry.get('actorType')!r}")
            if not isinstance(entry.get("actor"), str) or not entry["actor"].strip():
                errors.append(f"{label}: history[{idx}].actor must be non-empty")
            if "evidenceTier" in entry and entry["evidenceTier"] not in VALID_EVIDENCE_TIERS:
                errors.append(f"{label}: history[{idx}].evidenceTier invalid: {entry['evidenceTier']!r}")
            if not isinstance(entry.get("summary"), str) or len(entry["summary"].strip()) < 5:
                errors.append(f"{label}: history[{idx}].summary must be >= 5 chars")

    # Validate resolution consistency
    res = data.get("resolution")
    if status in ("resolved", "wontfix_intentional"):
        if not isinstance(res, dict):
            errors.append(f"{label}: status {status!r} requires a resolution object")
        else:
            for req in ("resolvedOn", "acceptedAlternativeId", "rationale", "actorType", "actor", "evidenceTier", "evidence"):
                if not isinstance(res.get(req), str) or not res[req].strip():
                    errors.append(f"{label}: resolution.{req} must be a non-empty string")
            if isinstance(res.get("resolvedOn"), str) and not DATE_RE.fullmatch(res["resolvedOn"]):
                errors.append(f"{label}: resolution.resolvedOn must be YYYY-MM-DD")
            if res.get("actorType") not in VALID_RESOLUTION_ACTOR_TYPES:
                errors.append(f"{label}: resolution.actorType invalid: {res.get('actorType')!r}")
            if res.get("evidenceTier") not in VALID_EVIDENCE_TIERS - {"deterministic_check"}:
                errors.append(f"{label}: resolution.evidenceTier invalid: {res.get('evidenceTier')!r}")
            if not isinstance(res.get("independentChecks"), list) or len(res["independentChecks"]) < 1:
                errors.append(f"{label}: resolution.independentChecks must be a non-empty array")
            if not isinstance(res.get("witnesses"), list) or len(res["witnesses"]) < 1:
                errors.append(f"{label}: resolution.witnesses must be a non-empty array")
            if "rules" in res:
                validate_rules_list(res["rules"], f"{label}: resolution.rules", errors)
            acc = res.get("acceptedAlternativeId")
            if acc not in alt_ids:
                errors.append(f"{label}: resolution.acceptedAlternativeId {acc!r} not in alternativesConsidered")
            if accepted_alt_ids != [acc]:
                errors.append(
                    f"{label}: exactly one alternative must have outcome='accepted' matching {acc!r}, got {accepted_alt_ids}"
                )
    else:
        if accepted_alt_ids:
            errors.append(f"{label}: status {status!r} cannot have an accepted alternative ({accepted_alt_ids})")

    # Edition-chapter compatibility check for tools/swarm/triage.py
    if scope == "edition_chapter":
        if "disputes" not in data or not isinstance(data["disputes"], list) or len(data["disputes"]) < 1:
            errors.append(f"{label}: edition_chapter disputes must include a non-empty 'disputes' array")


def validate_append_only_history(
    current_history: list[dict[str, Any]],
    prior_history: list[dict[str, Any]],
    label: str,
    errors: list[str],
) -> None:
    if len(current_history) < len(prior_history):
        errors.append(
            f"{label}: history shrank from {len(prior_history)} to {len(current_history)} entries (append-only rule)"
        )
        return
    for idx, prior in enumerate(prior_history):
        if current_history[idx] != prior:
            errors.append(
                f"{label}: history[{idx}] (seq={prior.get('seq')}) was modified (append-only rule)"
            )


def load_all_disputes(disputes_dir: Path = DISPUTES_DIR) -> list[tuple[Path, dict[str, Any]]]:
    rows: list[tuple[Path, dict[str, Any]]] = []
    if not disputes_dir.exists():
        return rows
    for path in sorted(disputes_dir.glob("*/*.json")):
        rows.append((path, json.loads(path.read_text(encoding="utf-8"))))
    return rows


def _git_prior_dispute_paths(repo_root: Path, base_ref: str) -> list[str]:
    proc = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", base_ref, "data/disputes"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return []
    return [line.strip() for line in proc.stdout.splitlines() if line.strip().endswith(".json")]


def _git_prior_json(repo_root: Path, base_ref: str, rel_path: Path) -> dict[str, Any] | None:
    proc = subprocess.run(
        ["git", "show", f"{base_ref}:{rel_path.as_posix()}"],
        cwd=repo_root,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        return None
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError:
        return None


def validate_policy_file(policy_path: Path, errors: list[str]) -> None:
    if not policy_path.exists():
        errors.append(f"{policy_path}: missing dispute policy file")
        return
    try:
        policy = json.loads(policy_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"{policy_path}: invalid JSON ({exc})")
        return
    check_no_scripture_text(policy, str(policy_path), errors)
    classes = policy.get("classes")
    if not isinstance(classes, dict):
        errors.append(f"{policy_path}: missing 'classes' object")
        return
    for cname in VALID_POLICY_CLASSES:
        if cname not in classes:
            errors.append(f"{policy_path}: missing policy class {cname!r}")


def validate_disputes_dir(
    repo_root: Path = REPO_ROOT,
    base_ref: str | None = None,
    check_rendered: bool = True,
) -> list[str]:
    errors: list[str] = []
    disputes_dir = repo_root / "data/disputes"
    policy_path = repo_root / "spec/dispute-policy.json"
    rendered_doc = repo_root / "docs/DISPUTES.md"

    validate_policy_file(policy_path, errors)

    seen_rel: set[str] = set()
    for path in sorted(disputes_dir.glob("*/*.json")):
        rel = path.relative_to(repo_root)
        seen_rel.add(rel.as_posix())
        expected_id = f"{path.parent.name}/{path.stem}"
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"{rel}: invalid JSON ({exc})")
            continue
        validate_dispute_record(data, expected_id, str(rel), errors)

        if base_ref and isinstance(data, dict) and isinstance(data.get("history"), list):
            prior = _git_prior_json(repo_root, base_ref, rel)
            if isinstance(prior, dict) and isinstance(prior.get("history"), list):
                validate_append_only_history(data["history"], prior["history"], str(rel), errors)

    if base_ref:
        for prior_rel in _git_prior_dispute_paths(repo_root, base_ref):
            if prior_rel not in seen_rel:
                errors.append(
                    f"{prior_rel}: dispute file deleted relative to {base_ref} (dispute records are append-only; close with status 'resolved' or 'wontfix_intentional' instead)"
                )

    if check_rendered:
        expected_md = render_disputes_markdown(disputes_dir, policy_path)
        if not rendered_doc.exists():
            errors.append("docs/DISPUTES.md is missing (run: python3 tools/disputes.py render)")
        elif rendered_doc.read_text(encoding="utf-8") != expected_md:
            errors.append("docs/DISPUTES.md is out of date (run: python3 tools/disputes.py render)")

    return errors


def _describe_checks(checks: dict[str, int]) -> str:
    parts = []
    if "round-trip" in checks:
        parts.append(f"{checks['round-trip']} round-trip")
    if "target-order" in checks:
        parts.append(f"{checks['target-order']} target-order")
    for k, v in sorted(checks.items()):
        if k not in ("round-trip", "target-order"):
            parts.append(f"{v} {k}")
    return " and ".join(parts)


def seed_invariant_disputes(
    failures_path: Path,
    disputes_dir: Path = DISPUTES_DIR,
    date_str: str | None = None,
) -> dict[str, int]:
    """Seed or update base-scheme disputes from check_invariants.py --failures JSONL."""
    date = date_str or dt.date.today().isoformat()
    scheme_rows: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    child_profiles: dict[tuple[str, str], set[str]] = defaultdict(set)

    with failures_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            book = row["ref"].split()[0]
            src, dst = row["src"], row["dst"]
            if src.startswith("yvp-") or dst.startswith("yvp-"):
                profile_id = src if src.startswith("yvp-") else dst
                parent_scheme = dst if src.startswith("yvp-") else src
                child_profiles[(parent_scheme, book)].add(profile_id)
                continue
            scheme = src if src != "org" else dst
            scheme_rows[(scheme, book)].append(row)

    created = 0
    updated = 0
    unchanged = 0

    for (scheme, book), rows in sorted(scheme_rows.items()):
        checks = dict(sorted(Counter(r["check"] for r in rows).items()))
        sample_refs: list[str] = []
        seen_refs: set[str] = set()
        for r in rows:
            ref = r["ref"]
            if ref not in seen_refs:
                seen_refs.add(ref)
                sample_refs.append(ref)
            if len(sample_refs) >= 8:
                break

        related = sorted(child_profiles.get((scheme, book), ()))
        out_dir = disputes_dir / scheme
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{book}-invariants.json"
        dispute_id = f"{scheme}/{book}-invariants"

        inv_summary = {
            "checks": checks,
            "totalFindings": len(rows),
            "sampleRefs": sample_refs,
            "sourceAudit": "docs/audits/resolver-invariants.md",
        }

        if out_path.exists():
            existing = json.loads(out_path.read_text(encoding="utf-8"))
            before = json.dumps(existing, sort_keys=True)
            existing["invariantSummary"] = inv_summary
            existing.setdefault("subject", {"target": scheme})["refs"] = sample_refs
            if related:
                existing["subject"]["relatedProfiles"] = related
            after = json.dumps(existing, sort_keys=True)
            if before != after:
                out_path.write_text(json.dumps(existing, indent=2) + "\n", encoding="utf-8")
                updated += 1
            else:
                unchanged += 1
            continue

        check_desc = _describe_checks(checks)
        subject: dict[str, Any] = {
            "target": scheme,
            "anchor": "org",
            "book": book,
            "refs": sample_refs,
        }
        if related:
            subject["relatedProfiles"] = related

        witnesses: list[dict[str, Any]] = [
            {
                "id": f"copenhagen-alliance:{scheme}",
                "kind": "copenhagen_alliance",
                "ref": f"data/compiled/schemes/{scheme}.json",
                "note": f"Compiled {scheme} scheme mappings for {book}.",
            },
            {
                "id": "resolver-invariants-audit",
                "kind": "audit_doc",
                "ref": "docs/audits/resolver-invariants.md",
                "note": f"Automated invariant audit ({check_desc} findings in {scheme} {book}).",
            },
        ]
        if scheme in SCHEME_AUDIT_DOCS:
            witnesses.append(
                {
                    "id": f"{scheme}-source-bounds-audit",
                    "kind": "audit_doc",
                    "ref": SCHEME_AUDIT_DOCS[scheme],
                    "note": f"Scheme-specific upstream audit for {scheme}.",
                }
            )

        record: dict[str, Any] = {
            "schemaVersion": "1.0.0",
            "id": dispute_id,
            "scope": "base_scheme",
            "category": "upstream_bug_vs_transposition",
            "status": "open",
            "decision": "dispute",
            "policyClass": "class_b_alignment_backed",
            "question": (
                f"In scheme '{scheme}' book {book}, are the {check_desc} invariant findings "
                f"(for example {sample_refs[0]}) upstream Copenhagen Alliance/Paratext bugs to patch, "
                f"or intentional textual transpositions/merges in the underlying witness?"
            ),
            "subject": subject,
            "invariantSummary": inv_summary,
            "alternativesConsidered": [
                {
                    "id": "patch_upstream_scheme",
                    "label": f"Patch {scheme} {book} mappings",
                    "summary": (
                        f"Add a cited patch under data/patches/{scheme}/ repairing colliding, "
                        f"out-of-bounds, or non-bijective upstream rules in {book}, backed by "
                        f"alignment corpora (MACULA/TAHOT) or STEPBible TVTMS."
                    ),
                    "outcome": "candidate",
                },
                {
                    "id": "wontfix_intentional_witness_order",
                    "label": "Preserve as intentional witness ordering",
                    "summary": (
                        f"Confirm that the non-bijective or reordered mappings in {scheme} {book} "
                        f"reflect genuine textual transpositions in the ancient witness and close as "
                        f"wontfix_intentional with cited alignment evidence."
                    ),
                    "outcome": "candidate",
                    "invariantWaiver": {
                        "checks": sorted(checks.keys()),
                        "reason": f"Pending scholarly/alignment verification of {scheme} {book}.",
                    },
                },
            ],
            "witnesses": witnesses,
            "history": [
                {
                    "seq": 1,
                    "date": date,
                    "event": "opened",
                    "actorType": "deterministic_audit",
                    "actor": "tools/check_invariants.py",
                    "evidenceTier": "deterministic_check",
                    "summary": f"Enumerated {len(rows)} invariant findings ({check_desc}) in {scheme} {book}.",
                }
            ],
        }
        out_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        created += 1

    return {"created": created, "updated": updated, "unchanged": unchanged}


def render_disputes_markdown(
    disputes_dir: Path = DISPUTES_DIR,
    policy_path: Path = POLICY_PATH,
) -> str:
    records = load_all_disputes(disputes_dir)
    policy = json.loads(policy_path.read_text(encoding="utf-8")) if policy_path.exists() else {}

    open_records = [(p, d) for p, d in records if d.get("status") == "open"]
    closed_records = [(p, d) for p, d in records if d.get("status") != "open"]

    open_edition = [(p, d) for p, d in open_records if d.get("scope") == "edition_chapter"]
    open_cross = [(p, d) for p, d in open_records if d.get("scope") == "cross_edition"]
    open_scheme = [(p, d) for p, d in open_records if d.get("scope") == "base_scheme"]

    open_scheme.sort(
        key=lambda item: (
            -(item[1].get("invariantSummary", {}).get("totalFindings", 0)),
            item[1]["subject"]["target"],
            item[1]["subject"].get("book", ""),
            item[1]["id"],
        )
    )

    lines: list[str] = [
        "# Scholarly disputes registry",
        "",
        "Generated deterministically from `data/disputes/*/*.json` by `python3 tools/disputes.py render`. Do not edit by hand.",
        "",
        f"Total disputes: **{len(records)}** (**{len(open_records)} open**: "
        f"edition chapters: {len(open_edition)}, cross-edition policy: {len(open_cross)}, "
        f"base-scheme clusters: {len(open_scheme)}; **{len(closed_records)} closed**).",
        "",
        "## How humans and agents submit or challenge a resolution",
        "",
        "1. Pick one atomic dispute file under `data/disputes/` below. Every file conforms to [`spec/schemas/dispute.schema.json`](../spec/schemas/dispute.schema.json) and contains zero Scripture text.",
        "2. Check the governing evidence bar in [`spec/dispute-policy.json`](../spec/dispute-policy.json) for the dispute's `policyClass`.",
        "3. Evaluate at least two `alternativesConsidered`, cite verifiable witnesses (Platform Bible IDs + packet SHA-256, eBible IDs, MACULA/TAHOT word IDs, or TVTMS rows), apply any profile/patch change plus conformance vectors, and append a new entry to `history[]` (never edit or delete prior entries).",
        "4. Regenerate this index and run all deterministic gates before opening a PR:",
        "",
        "```bash",
        "python3 tools/disputes.py render",
        "python3 tools/disputes.py check",
        "python3 tools/validate_repo.py",
        "```",
        "",
        "Any human scholar or higher-capability swarm with stronger witness evidence can challenge a closed ruling by opening a PR that appends a `challenged` or `reopened` event to `history[]`.",
        "",
    ]

    if policy.get("classes"):
        lines.extend(
            [
                "## Governance policy classes",
                "",
                "| Policy class | Current authority | Minimum witnesses | Swarm graduation bar |",
                "|---|---|---:|---|",
            ]
        )
        for cid, cdef in sorted(policy["classes"].items()):
            grad = cdef.get("swarmGraduation", {})
            bar = (
                f"{grad.get('targetAuthority', 'n/a')}: >= {grad.get('minGoldenSetCases', 0)} golden cases, "
                f">= {int(round(grad.get('minBlindAgreementRate', 0) * 100))}% blind agreement, "
                f"{grad.get('maxSilentCorruptionCount', 0)} silent corruptions"
            )
            lines.append(
                f"| `{cid}` | `{cdef.get('currentAuthority')}` | {cdef.get('minimumWitnesses', 0)} | {bar} |"
            )
        lines.append("")

    # Section 1: Open edition-chapter disputes
    lines.extend(
        [
            f"## Open edition-chapter disputes ({len(open_edition)})",
            "",
        ]
    )
    if open_edition:
        lines.extend(
            [
                "| Dispute | Edition | Ref | Category | Policy class | Question |",
                "|---|---|---|---|---|---|",
            ]
        )
        for path, d in open_edition:
            rel = f"../data/disputes/{path.parent.name}/{path.name}"
            subj = d["subject"]
            ref = f"{subj.get('book', '')} {subj.get('chapter', '')}".strip()
            q = d["question"].replace("|", "\\|")
            lines.append(
                f"| [`{d['id']}`]({rel}) | `{subj['target']}` | {ref} | `{d['category']}` | `{d['policyClass']}` | {q} |"
            )
    else:
        lines.append("None.")
    lines.append("")

    # Section 2: Open cross-edition policy disputes
    lines.extend(
        [
            f"## Open cross-edition policy disputes ({len(open_cross)})",
            "",
        ]
    )
    if open_cross:
        lines.extend(
            [
                "| Dispute | Target | Category | Policy class | Question |",
                "|---|---|---|---|---|",
            ]
        )
        for path, d in open_cross:
            rel = f"../data/disputes/{path.parent.name}/{path.name}"
            q = d["question"].replace("|", "\\|")
            lines.append(
                f"| [`{d['id']}`]({rel}) | `{d['subject']['target']}` | `{d['category']}` | `{d['policyClass']}` | {q} |"
            )
    else:
        lines.append("None.")
    lines.append("")

    # Section 3: Open base-scheme invariant disputes
    total_inv = sum(d.get("invariantSummary", {}).get("totalFindings", 0) for _, d in open_scheme)
    lines.extend(
        [
            f"## Open base-scheme scholarly and invariant disputes ({len(open_scheme)} clusters, {total_inv} findings)",
            "",
        ]
    )
    if open_scheme:
        lines.extend(
            [
                "| Dispute | Scheme | Book | Findings | Breakdown | Sample ref |",
                "|---|---|---|---:|---|---|",
            ]
        )
        for path, d in open_scheme:
            rel = f"../data/disputes/{path.parent.name}/{path.name}"
            inv = d.get("invariantSummary", {})
            subj = d["subject"]
            breakdown = _describe_checks(inv.get("checks", {}))
            if subj.get("relatedProfiles"):
                n_rel = len(subj["relatedProfiles"])
                noun = "child profile" if n_rel == 1 else "child profiles"
                breakdown += f" (+{n_rel} {noun})"
            sample = inv.get("sampleRefs", [""])[0]
            lines.append(
                f"| [`{d['id']}`]({rel}) | `{subj['target']}` | `{subj.get('book', '')}` | "
                f"{inv.get('totalFindings', 0)} | {breakdown} | `{sample}` |"
            )
    else:
        lines.append("None.")
    lines.append("")

    # Section 4: Closed disputes (audit log)
    lines.extend(
        [
            f"## Closed disputes ({len(closed_records)})",
            "",
        ]
    )
    if closed_records:
        lines.extend(
            [
                "| Dispute | Status | Accepted alternative | Actor | Evidence tier | Resolved on | History events |",
                "|---|---|---|---|---|---|---:|",
            ]
        )
        for path, d in closed_records:
            rel = f"../data/disputes/{path.parent.name}/{path.name}"
            res = d.get("resolution", {})
            actor = f"{res.get('actorType', '')}:{res.get('actor', '')}".strip(":")
            lines.append(
                f"| [`{d['id']}`]({rel}) | `{d['status']}` | `{res.get('acceptedAlternativeId', '')}` | "
                f"`{actor}` | `{res.get('evidenceTier', '')}` | {res.get('resolvedOn', '')} | {len(d.get('history', []))} |"
            )
    else:
        lines.append("None.")
    lines.append("")

    return "\n".join(lines)


def cmd_list(args: argparse.Namespace) -> int:
    records = load_all_disputes(args.disputes_dir)
    filtered = []
    for path, d in records:
        if args.status != "all" and d.get("status") != args.status:
            continue
        if args.scope and d.get("scope") != args.scope:
            continue
        if args.policy_class and d.get("policyClass") != args.policy_class:
            continue
        if args.target and d.get("subject", {}).get("target") != args.target:
            continue
        filtered.append((path, d))

    if args.format == "json":
        payload = [
            {
                "id": d["id"],
                "scope": d["scope"],
                "status": d["status"],
                "category": d["category"],
                "policyClass": d["policyClass"],
                "target": d["subject"]["target"],
                "book": d["subject"].get("book"),
                "chapter": d["subject"].get("chapter"),
                "findings": d.get("invariantSummary", {}).get("totalFindings"),
                "historyCount": len(d.get("history", [])),
                "question": d["question"],
            }
            for _, d in filtered
        ]
        print(json.dumps(payload, indent=2))
        return 0

    for _, d in filtered:
        extra = ""
        if "invariantSummary" in d:
            extra = f" [{d['invariantSummary']['totalFindings']} findings]"
        print(f"{d['status']:20s} {d['scope']:15s} {d['policyClass']:24s} {d['id']}{extra}")
    print(f"\nTotal: {len(filtered)} disputes")
    return 0


def cmd_seed_invariants(args: argparse.Namespace) -> int:
    summary = seed_invariant_disputes(args.failures, args.disputes_dir, args.date)
    print(json.dumps(summary, indent=2))
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    md = render_disputes_markdown(args.disputes_dir, args.policy)
    args.out.write_text(md, encoding="utf-8")
    print(f"Wrote {args.out.relative_to(REPO_ROOT) if args.out.is_relative_to(REPO_ROOT) else args.out}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    errors = validate_disputes_dir(
        repo_root=REPO_ROOT,
        base_ref=args.base_ref,
        check_rendered=not args.skip_render_check,
    )
    if errors:
        sys.stderr.write("Dispute validation failed:\n" + "\n".join(f"  - {e}" for e in errors) + "\n")
        return 1
    records = load_all_disputes(DISPUTES_DIR)
    open_count = sum(1 for _, d in records if d.get("status") == "open")
    print(f"Disputes OK: {len(records)} files ({open_count} open, {len(records) - open_count} closed).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_list = sub.add_parser("list", help="List disputes")
    p_list.add_argument("--disputes-dir", type=Path, default=DISPUTES_DIR)
    p_list.add_argument("--status", default="open", choices=["all", *sorted(VALID_STATUSES)])
    p_list.add_argument("--scope", choices=sorted(VALID_SCOPES))
    p_list.add_argument("--policy-class", choices=sorted(VALID_POLICY_CLASSES))
    p_list.add_argument("--target", help="Filter by subject.target")
    p_list.add_argument("--format", default="table", choices=["table", "json"])
    p_list.set_defaults(func=cmd_list)

    p_seed = sub.add_parser("seed-invariants", help="Seed base-scheme disputes from check_invariants.py JSONL")
    p_seed.add_argument("--failures", type=Path, required=True, help="JSONL file from check_invariants.py --failures")
    p_seed.add_argument("--disputes-dir", type=Path, default=DISPUTES_DIR)
    p_seed.add_argument("--date", help="ISO date YYYY-MM-DD (defaults to today)")
    p_seed.set_defaults(func=cmd_seed_invariants)

    p_render = sub.add_parser("render", help="Generate docs/DISPUTES.md")
    p_render.add_argument("--disputes-dir", type=Path, default=DISPUTES_DIR)
    p_render.add_argument("--policy", type=Path, default=POLICY_PATH)
    p_render.add_argument("--out", type=Path, default=RENDERED_DOC)
    p_render.set_defaults(func=cmd_render)

    p_check = sub.add_parser("check", help="Validate disputes, append-only history, and docs/DISPUTES.md")
    p_check.add_argument("--base-ref", help="Optional git ref to enforce append-only history against")
    p_check.add_argument("--skip-render-check", action="store_true")
    p_check.set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
