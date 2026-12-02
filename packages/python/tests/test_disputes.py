"""Tests for the unified scholarly dispute registry, validator, seeder, and renderer."""

from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import disputes


def sample_open_dispute() -> dict:
    return {
        "schemaVersion": "1.0.0",
        "id": "yvp-999-test/GEN-1",
        "scope": "edition_chapter",
        "category": "clause_boundary",
        "status": "open",
        "decision": "dispute",
        "policyClass": "class_a_multi_witness",
        "question": "Does test edition GEN 1:1 split across Original GEN 1:1-2?",
        "subject": {
            "target": "yvp-999-test",
            "anchor": "yvp-130-tojb2011",
            "book": "GEN",
            "chapter": 1,
            "refs": ["GEN 1:1"],
        },
        "alternativesConsidered": [
            {
                "id": "split_rule",
                "label": "Split GEN 1:1",
                "summary": "Map GEN 1:1 to GEN 1:1-2 as a split.",
                "outcome": "candidate",
            },
            {
                "id": "keep_whole",
                "label": "Keep whole-verse mapping",
                "summary": "Keep GEN 1:1 mapped to GEN 1:1.",
                "outcome": "candidate",
            },
        ],
        "witnesses": [
            {
                "id": "yvp-999-test",
                "kind": "yvp_edition",
                "ref": "GEN 1:1-31",
            }
        ],
        "history": [
            {
                "seq": 1,
                "date": "2026-12-02",
                "event": "opened",
                "actorType": "swarm",
                "actor": "chapter-pilot",
                "evidenceTier": "witness_verified",
                "summary": "Workers disagreed on GEN 1:1 boundary.",
            }
        ],
        "disputes": [
            {
                "source": "GEN 1:1",
                "workerA": {"targets": ["GEN 1:1", "GEN 1:2"], "kind": "split"},
                "workerB": {"targets": ["GEN 1:1"], "kind": "renumber"},
            }
        ],
    }


def sample_resolved_dispute() -> dict:
    doc = sample_open_dispute()
    doc["status"] = "resolved"
    doc["decision"] = "resolved"
    doc["alternativesConsidered"][0]["outcome"] = "accepted"
    doc["alternativesConsidered"][1]["outcome"] = "rejected"
    doc["history"].append(
        {
            "seq": 2,
            "date": "2026-12-02",
            "event": "resolved",
            "actorType": "human",
            "actor": "reviewer",
            "evidenceTier": "witness_verified",
            "summary": "Confirmed split boundary against second witness.",
        }
    )
    doc["resolution"] = {
        "resolvedOn": "2026-12-02",
        "acceptedAlternativeId": "split_rule",
        "rationale": "Confirmed by two independent witnesses.",
        "actorType": "human",
        "actor": "reviewer",
        "evidenceTier": "witness_verified",
        "witnesses": ["yvp-999-test", "ebible:test"],
        "evidence": "docs/audits/test-audit.md",
        "independentChecks": ["dual-worker", "conformance-all-runtimes"],
    }
    return doc


class DisputesRegistryTest(unittest.TestCase):
    def test_valid_open_and_resolved_disputes_pass(self) -> None:
        errors: list[str] = []
        disputes.validate_dispute_record(sample_open_dispute(), "yvp-999-test/GEN-1", "open.json", errors)
        disputes.validate_dispute_record(sample_resolved_dispute(), "yvp-999-test/GEN-1", "resolved.json", errors)
        self.assertEqual(errors, [])

    def test_wontfix_intentional_dispute_passes(self) -> None:
        doc = sample_resolved_dispute()
        doc["status"] = "wontfix_intentional"
        doc["decision"] = "wontfix_intentional"
        doc["history"][-1]["event"] = "wontfix_intentional"
        errors: list[str] = []
        disputes.validate_dispute_record(doc, "yvp-999-test/GEN-1", "wontfix.json", errors)
        self.assertEqual(errors, [])

    def test_rejects_scripture_text_keys(self) -> None:
        doc = sample_open_dispute()
        doc["witnesses"][0]["verseText"] = "forbidden"
        errors: list[str] = []
        disputes.validate_dispute_record(doc, "yvp-999-test/GEN-1", "bad.json", errors)
        self.assertTrue(any("forbidden text key" in e for e in errors))

    def test_rejects_fewer_than_two_alternatives(self) -> None:
        doc = sample_open_dispute()
        doc["alternativesConsidered"] = doc["alternativesConsidered"][:1]
        errors: list[str] = []
        disputes.validate_dispute_record(doc, "yvp-999-test/GEN-1", "bad.json", errors)
        self.assertTrue(any("at least 2" in e for e in errors))

    def test_closed_dispute_requires_matching_accepted_alternative(self) -> None:
        doc = sample_resolved_dispute()
        doc["resolution"]["acceptedAlternativeId"] = "nonexistent"
        errors: list[str] = []
        disputes.validate_dispute_record(doc, "yvp-999-test/GEN-1", "bad.json", errors)
        self.assertTrue(any("acceptedAlternativeId" in e for e in errors))

    def test_status_and_decision_must_stay_in_sync(self) -> None:
        doc = sample_open_dispute()
        doc["decision"] = "resolved"
        errors: list[str] = []
        disputes.validate_dispute_record(doc, "yvp-999-test/GEN-1", "bad.json", errors)
        self.assertTrue(any("decision" in e for e in errors))

    def test_append_only_history_enforced(self) -> None:
        prior = sample_resolved_dispute()["history"]

        # Appending a challenge event is valid
        appended = copy.deepcopy(prior) + [
            {
                "seq": 3,
                "date": "2026-12-03",
                "event": "challenged",
                "actorType": "swarm",
                "actor": "challenger-v3",
                "evidenceTier": "alignment_backed",
                "summary": "New alignment evidence submitted.",
            }
        ]
        errors: list[str] = []
        disputes.validate_append_only_history(appended, prior, "d.json", errors)
        self.assertEqual(errors, [])

        # Editing an earlier entry fails
        edited = copy.deepcopy(prior)
        edited[0]["summary"] = "Rewritten history"
        errors = []
        disputes.validate_append_only_history(edited, prior, "d.json", errors)
        self.assertTrue(any("was modified" in e for e in errors))

        # Shrinking history fails
        errors = []
        disputes.validate_append_only_history(prior[:1], prior, "d.json", errors)
        self.assertTrue(any("shrank" in e for e in errors))

    def test_seed_invariants_is_idempotent_and_folds_child_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            disputes_dir = tmp_path / "disputes"
            failures = tmp_path / "failures.jsonl"
            failures.write_text(
                "\n".join(
                    [
                        json.dumps({"src": "rsc", "dst": "org", "ref": "ROM 14:25-15:1", "check": "target-order"}),
                        json.dumps({"src": "org", "dst": "rsc", "ref": "ROM 16:24-26", "check": "target-order"}),
                        json.dumps({"src": "yvp-143-nrt", "dst": "rsc", "ref": "ROM 16:24-26", "check": "target-order"}),
                    ]
                )
                + "\n",
                encoding="utf-8",
            )

            first = disputes.seed_invariant_disputes(
                failures, disputes_dir=disputes_dir, date_str="2026-12-02"
            )
            self.assertEqual(first, {"created": 1, "updated": 0, "unchanged": 0})
            seeded_path = disputes_dir / "rsc/ROM-invariants.json"
            seeded = json.loads(seeded_path.read_text(encoding="utf-8"))
            self.assertEqual(seeded["subject"]["relatedProfiles"], ["yvp-143-nrt"])
            self.assertEqual(seeded["invariantSummary"]["totalFindings"], 2)

            # Mutate status/history to simulate a human resolution and re-seed: must NOT clobber
            seeded["status"] = "wontfix_intentional"
            seeded["decision"] = "wontfix_intentional"
            seeded["history"].append(
                {
                    "seq": 2,
                    "date": "2026-12-03",
                    "event": "wontfix_intentional",
                    "actorType": "human",
                    "actor": "scholar",
                    "evidenceTier": "scholar_reviewed",
                    "summary": "Byzantine Romans doxology placement is intentional.",
                }
            )
            seeded_path.write_text(json.dumps(seeded, indent=2) + "\n", encoding="utf-8")

            second = disputes.seed_invariant_disputes(
                failures, disputes_dir=disputes_dir, date_str="2026-12-04"
            )
            self.assertEqual(second["created"], 0)
            after = json.loads(seeded_path.read_text(encoding="utf-8"))
            self.assertEqual(after["status"], "wontfix_intentional")
            self.assertEqual(len(after["history"]), 2)

    def test_repo_disputes_directory_is_valid_and_rendered(self) -> None:
        errors = disputes.validate_disputes_dir(ROOT, check_rendered=True)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
