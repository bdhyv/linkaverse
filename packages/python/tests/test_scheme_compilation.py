"""Reproducible inputs and sequential patch semantics, without a network or user cache."""

import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import copenhagen
from compile_schemes import SCHEME_META, compile_scheme, main
from standard_inputs import verified_bytes


class StandardInputTests(unittest.TestCase):
    def test_compiled_sources_are_pinned(self):
        self.assertEqual(set(SCHEME_META), set(copenhagen.SHA256))
        for name in SCHEME_META:
            path = ROOT / "data/compiled/schemes" / f"{name}.json"
            source = json.loads(path.read_text())["sources"][0]
            self.assertEqual(source["commit"], copenhagen.REVISION)
            self.assertEqual(source["url"], f"{copenhagen.SOURCE}/{name}.json")

    def test_offline_mode_and_corrupt_cache_never_open_network_or_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp, patch("urllib.request.urlopen") as request:
            root = Path(tmp)
            with self.assertRaisesRegex(ValueError, "missing offline"):
                copenhagen.fetch_scheme("eng", root, offline=True)
            path = root / "eng.json"
            path.write_bytes(b"{}")
            for offline in (True, False):
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    copenhagen.fetch_scheme("eng", root, offline=offline)
            request.assert_not_called()
            self.assertEqual(path.read_bytes(), b"{}")

    def test_only_verified_raw_bytes_enter_cache(self):
        raw = b'{"maxVerses":{}}\r\n'
        digest = hashlib.sha256(raw).hexdigest()
        with tempfile.TemporaryDirectory() as tmp, patch("urllib.request.urlopen") as request:
            path = Path(tmp) / "example" / "eng.json"
            request.side_effect = [io.BytesIO(b"{}"), io.BytesIO(raw)]
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                verified_bytes("fixture", path, digest, offline=False)
            self.assertFalse(path.exists())
            self.assertEqual(verified_bytes("fixture", path, digest, offline=False), raw)
            self.assertEqual(verified_bytes("fixture", path, digest, offline=True), raw)
            self.assertEqual(request.call_count, 2)
            self.assertEqual(path.read_bytes(), raw)


class SchemeCompilationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.patches = Path(tmp.name) / "patches"
        (self.patches / "eng").mkdir(parents=True)
        self.out = Path(tmp.name) / "compiled"
        self.args = ["--patches-dir", str(self.patches), "--out-dir", str(self.out), "--offline"]
        self.upstream = {"maxVerses": {"AAA": [4]}, "mappedVerses": {"AAA 1:1": "AAA 1:2"},
                         "partialVerses": {"AAA 1:3": ["-", "a ", "c"]}}
        self.rule = {"source": "AAA 1:1", "target": "AAA 1:3", "kind": "renumber",
                     "provenance": "synthetic fixture"}

    def write_patch(self, name="first", **changes):
        doc = {"scheme": "eng", "schemaVersion": "1.0.0", "topic": "fixture", "sources": ["fixture"],
               "tier": "tier_0_mechanical", "remove": [], "add": [], **changes}
        (self.patches / "eng" / f"{name}.json").write_text(json.dumps(doc))

    def test_replace_upstream_then_supersede_added_rule(self):
        self.write_patch(remove=["AAA 1:1"], add=[self.rule])
        replacement = {**self.rule, "target": "AAA 1:4"}
        self.write_patch("second", remove=["AAA 1:1"], add=[replacement])
        result = compile_scheme("eng", self.upstream, self.patches)
        self.assertEqual(result["mappings"], [replacement])
        self.assertEqual(result["partialVerses"]["AAA 1:3"], ["-", "a", "c"])
        self.assertEqual(self.upstream["partialVerses"]["AAA 1:3"], ["-", "a ", "c"])
        self.assertEqual(self.upstream["mappedVerses"]["AAA 1:1"], "AAA 1:2")

    def test_reject_noop_removals_conflicting_additions_and_abstentions(self):
        entry = {"ref": "AAA 1:4", "reason": "editorial_reordering"}
        for change, reason in (({"remove": ["AAA 1:4"]}, "no active rule"),
                               ({"remove": ["AAA 1:1"] * 2}, "no active rule"),
                               ({"add": [self.rule]}, "explicitly remove"),
                               ({"unmapped": [entry, {**entry, "side": "both"}]}, "duplicate unmapped"),
                               ({"tier": "guess"}, "outside enum")):
            self.write_patch(**change)
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, reason):
                compile_scheme("eng", self.upstream, self.patches)

    def test_failed_late_input_does_not_publish_any_output(self):
        def load(name, *args, **kwargs):
            if name == "ethiopian_custom":
                raise ValueError("bad final input")
            return {"maxVerses": {"AAA": [1]}}

        self.out.mkdir()
        existing = self.out / "org.json"
        existing.write_bytes(b"unchanged")
        with patch("compile_schemes.fetch_scheme", load), redirect_stderr(io.StringIO()) as err:
            with self.assertRaises(SystemExit):
                main(self.args)
            self.assertIn("bad final input", err.getvalue())
        self.assertEqual(list(self.out.iterdir()), [existing])
        self.assertEqual(existing.read_bytes(), b"unchanged")

    def test_check_is_read_only_and_detects_extra_missing_and_stale_outputs(self):
        with patch("compile_schemes.fetch_scheme", return_value={"maxVerses": {"AAA": [1]}}), \
                redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main(self.args + ["--check"]), 1)
            self.assertFalse(self.out.exists())
            self.assertEqual(main(self.args), 0)
            self.assertEqual(main(self.args + ["--check"]), 0)
            extra = self.out / "unknown.json"
            extra.write_bytes(b"{}")
            self.assertEqual(main(self.args + ["--check"]), 1)
            self.assertIn(str(extra), err.getvalue())
            extra.unlink()
            self.write_patch(replaceMaxVerses={"AAA": [2]})
            self.assertEqual(main(self.args + ["--check"]), 1)
            self.assertEqual(json.loads((self.out / "eng.json").read_text())["maxVerses"]["AAA"], [1])
