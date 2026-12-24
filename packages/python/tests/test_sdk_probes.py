"""Guard differential coverage independently of the runtime under comparison."""

import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from linkaverse import LinkaverseEngine

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
from sdk_probes import build


class CatalogProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = LinkaverseEngine.from_directories()
        cls.data = build(cls.engine)
        cls.cases = {(c["source"], c["target"], c["sourceRef"]): c for c in cls.data["cases"]}

    def test_all_ids_and_statuses_are_exercised_without_duplicate_inputs(self):
        keys = list(self.cases)
        self.assertEqual(len(keys), len(self.data["cases"]))
        self.assertEqual(keys, sorted(keys))
        registered = {p.stem for p in (ROOT / "registry/profiles").glob("*.json")}
        self.assertTrue(registered <= {src for src, _, _ in keys})
        self.assertTrue(registered <= {dst for _, dst, _ in keys})
        self.assertEqual(set(self.data["aliases"].values()), {p for p in registered if p.startswith("yvp-")})
        schema = json.loads((ROOT / "spec/schemas/resolution-result.schema.json").read_text())
        self.assertEqual({c["status"] for c in self.cases.values()}, set(schema["properties"]["status"]["enum"]))

    def test_each_edition_has_a_rejected_source_and_every_printed_anomaly_is_probed(self):
        rejected = {src for (src, _, _), c in self.cases.items()
                    if c["status"] == "unmapped" and not c["targets"] and not c["hops"] and not c["fallback"]}
        for pid, profile in self.engine.profiles.items():
            self.assertIn(pid, rejected)
            base = profile.base_scheme
            for ref in profile.omissions:
                self.assertIn((base, pid, ref), self.cases)
                self.assertIn((pid, base, ref), self.cases)
            for bridge in profile.bridges:
                self.assertIn((base, pid, bridge.end_point.format()), self.cases)
                self.assertIn((pid, base, bridge.format()), self.cases)

    def test_does_not_use_a_broken_numeric_index_as_ground_truth(self):
        with patch.object(self.engine, "profile_id_for_youversion", return_value=None):
            with self.assertRaisesRegex(ValueError, "inconsistent YouVersion lookup"):
                build(self.engine)
