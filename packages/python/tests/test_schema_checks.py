"""Negative controls for the offline gate and its published data contracts."""

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from linkaverse import LinkaverseEngine
from linkaverse.cli import main as cli
from schema_checks import Schema, read_json
from validate_repo import check_cases, check_schemas, check_summary, json_sources


class SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schemas = {p: read_json(p) for p in (ROOT / "spec/schemas").glob("*.schema.json")}

    def validate(self, path, data):
        errors = []
        check_schemas(ROOT, {**self.schemas, ROOT / path: data}, errors)
        return "\n".join(errors)

    def test_strict_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.json"
            for raw in ('[{"ref":1,"ref":2}]', "NaN", "Infinity", "-Infinity", "1e999"):
                path.write_text(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    read_json(path)

    def test_new_sources_but_not_builds_other_worktrees_or_raw_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("data/raw/input.json", ".cache/run.json", "nested/.git",
                         "nested/test.json", "registry/profiles/new.json", "packages/swift/.build/x.json"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.touch()
            self.assertEqual(list(json_sources(root)), [root / "registry/profiles/new.json"])

    def test_new_keywords_bad_patterns_and_unregistered_references_fail_closed(self):
        for rule in ([], {"items": {"maxLength": 3}}, {"pattern": "["}, {"required": "id"},
                     {"$ref": "https://example.org/schema#/$defs/example"}, {"$ref": "#/$defs/missing"},
                     {"$defs": {"a": {"$ref": "#/$defs/a"}}}):
            with self.subTest(rule=rule), self.assertRaises(ValueError):
                Schema(rule)

    def test_patch_and_compiled_rules_share_the_same_contract(self):
        path = "data/patches/eng/example.json"
        rule = {"source": "AAA 1:1", "target": "AAA 1:2", "kind": "renumber", "provenance": "fixture"}
        patch = {"schemaVersion": "1.0.0", "topic": "fixture", "scheme": "eng",
                 "tier": "tier_0_mechanical", "sources": ["fixture"], "add": [rule], "remove": []}
        self.assertEqual(self.validate(path, patch), "")
        for change in ({"tier": "unknown"}, {"sources": [" "]}, {"sources": []}, {"typo": []},
                       {"replaceMaxVerses": {"AAA": [True]}}, {"replaceMaxVerses": {"AA": [2]}},
                       {"unmapped": [{"ref": "AAA", "reason": "unknown"}]}):
            with self.subTest(change=change):
                self.assertIn(path, self.validate(path, {**patch, **change}))
        for key, value in (("kind", "renumbered"), ("source", "AAA"), ("provenance", " ")):
            error = self.validate(path, {**patch, "add": [{**rule, key: value}]})
            self.assertIn(f"$.add[0].{key}", error)

    def test_misplaced_or_non_object_documents_cannot_skip_the_gate(self):
        for path in ("registry/profiles/nested/test.json", "data/patches/test.json",
                     "data/compiled/schemes/test.json", "data/disputes/eng/test.json", "conformance/v1/test.json"):
            with self.subTest(path=path):
                self.assertIn(path, self.validate(path, []))

    def test_unknown_fallback_fields_and_non_boolean_flags(self):
        path = "conformance/v1/test.json"
        case = {"id": "sample", "category": "textual_variant", "source": "a", "sourceRef": "AAA 1:1",
                "target": "b", "expected": {"status": "absent_textual_variant", "targets": []}}
        suite = {"suiteVersion": "1.0.0", "name": "sample", "cases": [case]}
        self.assertEqual(self.validate(path, suite), "")
        for change in ({"fallbackAnchor": "AAA 1:2"}, {"fallback": {"ref": "AAA 1:2", "inFootnote": 0}},
                       {"fallback": {"inFootnote": False}}):
            case["expected"] = {"status": "absent_textual_variant", "targets": [], **change}
            self.assertIn("$.cases[0].expected", self.validate(path, suite))

    def test_semantic_errors_across_suites(self):
        case = {"id": "sample", "source": "a", "target": "b",
                "expected": {"status": "unmapped", "targets": ["AAA 1:1"],
                             "fallbackRef": None, "fallback": {"ref": "AAA 1:2"}}}
        errors = []
        check_cases({"first": {"cases": [case]}, "second": {"cases": [case]}}, {"a"}, errors)
        for fragment in ("duplicate case", "unknown target", "targets inconsistent", "conflicting fallback"):
            self.assertIn(fragment, "\n".join(errors))

    def test_zero_findings_are_only_allowed_after_resolution(self):
        summary = {"checks": {}, "totalFindings": 0, "sampleRefs": []}
        errors = []
        check_summary({"status": "resolved", "invariantSummary": summary}, ROOT, errors)
        self.assertFalse(errors)
        check_summary({"status": "open", "invariantSummary": summary}, ROOT, errors)
        self.assertEqual(len(errors), 1)
        summary["checks"] = {"source": 1}
        check_summary({"status": "resolved", "invariantSummary": summary}, ROOT, errors)
        self.assertIn("totalFindings", errors[-1])

    def test_empty_conformance_directory_fails(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(cli(["conformance", "--suite-dir", directory]), 1)
            self.assertIn("no cases found", err.getvalue())

    def test_serialized_results_match_the_wire_contract(self):
        schema = Schema(self.schemas[ROOT / "spec/schemas/resolution-result.schema.json"])
        engine = LinkaverseEngine.from_directories()
        for path in sorted((ROOT / "conformance/v1").glob("*.json")):
            for case in read_json(path)["cases"]:
                result = engine.resolve(case["sourceRef"], case["source"], case["target"])
                self.assertEqual(list(schema.errors(result.to_dict())), [], case["id"])
