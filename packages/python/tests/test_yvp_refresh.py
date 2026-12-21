"""Registry imports and repeat runs against a synthetic, offline catalog."""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/yvp"))
import batch_extract
import extract_profile as ext


class RefreshTest(unittest.TestCase):
    def setUp(self):
        stack = contextlib.ExitStack()
        self.addCleanup(stack.close)
        self.root = Path(stack.enter_context(tempfile.TemporaryDirectory()))
        self.registry = self.root / "registry/profiles"
        self.registry.mkdir(parents=True)
        self.old = self.registry / "yvp-1-old.json"
        self.original = json.dumps({"id": self.old.stem, "externalIds": {"youversion": 1},
                                    "mappingOverrides": [{"source": "AAA 1:1", "target": "AAA 1:2",
                                                          "kind": "renumber"}]})
        self.old.write_text(self.original)
        catalog = self.root / "data/yvp/catalog.json"
        catalog.parent.mkdir(parents=True)
        catalog.write_text(json.dumps({"bibles": [{"id": 1, "abbreviation": "NEW"},
                                                 {"id": 2, "abbreviation": "TWO"}]}))
        schemes = self.root / "data/compiled/schemes"
        schemes.mkdir(parents=True)
        (schemes / "eng.json").write_text(json.dumps({"id": "eng", "maxVerses": {"AAA": [2, 3]}}))
        prefilter = ext._load_prefilter()
        stack.enter_context(patch.object(ext, "_load_prefilter", return_value=prefilter))
        stack.enter_context(patch.object(batch_extract, "_load_extractor", return_value=ext))
        for mod in (ext, batch_extract):
            stack.enter_context(patch.object(mod, "REPO_ROOT", self.root))
        stack.enter_context(patch.dict(os.environ, YVP_APP_KEY="fixture"))
        self.out = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
        self.err = stack.enter_context(contextlib.redirect_stderr(io.StringIO()))
        self.api = stack.enter_context(patch.object(ext, "api_get", return_value={
            "books": [{"id": "AAA", "chapters": [{"id": "1", "verses": [{"id": "2"}]}]}]}))

    def test_changed_abbreviation_refresh_is_separate(self):
        for _ in range(2):
            self.assertEqual(ext.main(["--bible-id", "1"]), 0)
        self.assertEqual(self.old.read_text(), self.original)
        self.assertEqual(list(self.registry.iterdir()), [self.old])
        draft = json.loads((self.root / ".cache/yvp/drafts/yvp-1-new.json").read_text())
        packet = json.loads((self.root / ".cache/yvp/tasks/yvp-1-new.json").read_text())
        self.assertEqual(draft["maxVerseOverrides"], {"AAA": {"2": 0}})
        self.assertEqual(draft["fingerprint"], packet["fingerprint"])

    def test_registry_and_task_cannot_be_clobbered_by_explicit_paths(self):
        alias = self.root / "alias.json"
        alias.symlink_to(self.old)
        for flags in (["--out-profile", str(self.old)], ["--task-out", str(self.old)],
                      ["--out-profile", str(alias)], ["--task-out", str(alias)],
                      ["--out-profile", str(self.registry / "yvp-1-new.json")],
                      ["--out-profile", str(self.root / "draft"), "--task-out", str(self.root / "draft")]):
            with self.subTest(flags=flags):
                self.assertNotEqual(ext.main(["--bible-id", "1", *flags]), 0)
                self.assertEqual(self.old.read_text(), self.original)
        self.api.assert_not_called()

    def test_no_partial_publish_if_prefilter_or_task_fails(self):
        with patch.object(ext, "_load_prefilter", side_effect=ValueError("failed")), self.assertRaises(ValueError):
            ext.main(["--bible-id", "2"])
        with self.assertRaises(OSError):
            ext.main(["--bible-id", "2", "--task-out", str(self.root)])
        self.assertEqual(list(self.registry.iterdir()), [self.old])

    def test_concurrent_create_preserves_first_writer(self):
        with self.assertRaises(FileExistsError):
            ext.write_json(self.old, {}, create_only=True)
        self.assertEqual(self.old.read_text(), self.original)
        self.assertEqual(list(self.registry.iterdir()), [self.old])

    def test_limit_applies_after_skip_and_first_import_is_create_only(self):
        self.assertEqual(batch_extract.main(["--limit", "1", "--delay", "0"]), 0)
        self.api.assert_called_once_with("/v1/bibles/2/index", "fixture")
        new = self.registry / "yvp-2-two.json"
        self.assertEqual(json.loads(new.read_text())["id"], new.stem)
        self.assertTrue((self.root / ".cache/swarm/tasks/yvp-2-two.json").is_file())
        new.write_text("prior review")
        self.assertEqual(ext.main(["--bible-id", "2"]), 0)
        self.assertEqual(new.read_text(), "prior review")

    def test_batch_legacy_overwrite_and_refresh_never_erase_reviews(self):
        for flag in ("--overwrite", "--refresh"):
            self.assertEqual(batch_extract.main([flag, "--workers", "2", "--delay", "0"]), 0)
            self.assertEqual(self.old.read_text(), self.original)
            self.assertFalse((self.registry / "yvp-1-new.json").exists())
        self.assertIn("drafts=2", self.out.getvalue())

    def test_empty_index_fails_batch_and_broken_registry_stops_before_fetch(self):
        self.api.return_value = {"books": []}
        self.assertNotEqual(batch_extract.main(["--delay", "0"]), 0)
        self.assertIn("failed=1", self.out.getvalue())
        self.api.reset_mock()
        self.old.write_text("{}")
        self.assertNotEqual(batch_extract.main(["--refresh", "--delay", "0"]), 0)
        self.api.assert_not_called()
