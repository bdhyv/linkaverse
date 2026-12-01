"""Exercise the offline fingerprint worklist through its CLI."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[3] / "tools/yvp/cluster_fingerprints.py"


class TestFingerprintClusters(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)

    def cluster(self):
        return subprocess.run(
            [sys.executable, str(SCRIPT), "--profiles-dir", str(self.directory)],
            capture_output=True, text=True,
        )

    def test_groups_matching_counts_across_editions(self):
        first = "sha256:" + "a" * 64
        second = "sha256:" + "b" * 64
        for name, digest in [("yvp-3-c", first), ("yvp-2-b", second), ("yvp-1-a", first)]:
            profile = {"id": name, "fingerprint": digest}
            (self.directory / f"{name}.json").write_text(json.dumps(profile))
        (self.directory / "other.json").write_text("{}")
        result = self.cluster()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [
            {"fingerprint": first, "representative": "yvp-1-a", "profiles": ["yvp-1-a", "yvp-3-c"]},
            {"fingerprint": second, "representative": "yvp-2-b", "profiles": ["yvp-2-b"]},
        ])

    def test_invalid_fingerprint_does_not_emit_a_worklist(self):
        path = self.directory / "yvp-1-a.json"
        path.write_text(json.dumps({"id": path.stem, "fingerprint": "sha256:"}))
        result = self.cluster()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(path.name, result.stderr)
        self.assertEqual(result.stdout, "")
