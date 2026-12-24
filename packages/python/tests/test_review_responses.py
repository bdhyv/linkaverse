"""Exercise the offline CLI with synthetic chapters and an isolated cache."""

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/swarm"))
import review_batch as batch
import review_plan as plan
import review_responses as cli
import witness_packets
from profile_counts import compute_fingerprint

PRIVATE = "private-fixture"


def campaign():
    base = {"id": "eng", "maxVerses": {"AAA": [3]}}
    profiles, catalog = [], []
    for bid in range(1, 28):
        profile = {"id": f"yvp-{bid}-demo", "externalIds": {"youversion": bid}, "baseScheme": "eng",
                   "language": "en", "canon": {"type": "custom", "books": ["AAA"]},
                   "fingerprint": compute_fingerprint(base["maxVerses"])}
        if bid != 1:
            profile["omissions"] = [{"ref": "AAA 1:2", "reason": "editorial"}]
        profiles.append(profile)
        catalog.append({"id": bid, "books": ["AAA"]})
    return plan.Campaign(profiles, {"eng": base}, catalog, {}, {})


def save(path, obj):
    path.write_text(json.dumps(obj), encoding="utf-8")


class ReviewResponsesTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory(prefix=PRIVATE)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.c = campaign()
        for mock in (patch.object(witness_packets, "ROOT", self.root),
                     patch.object(plan.Campaign, "load", return_value=self.c),
                     patch.object(batch, "fetch_chapters", side_effect=AssertionError("Unexpected fetch"))):
            mock.start()
            self.addCleanup(mock.stop)
        cache = self.root / ".cache"
        self.pairs, self.packets, self.a, self.b = (cache / name for name in ("pairs", "packets", "a", "b"))
        for folder in (self.pairs, self.a, self.b):
            folder.mkdir(parents=True)
        self.manifest = self.root / "plan.json"
        self.page = plan.schedule(self.c, 1, size=4)
        self.items = self.page["items"]
        save(self.manifest, self.page)
        for item in self.items:
            self.make_pair(item)

    def make_pair(self, item):
        pair = batch.make_pair(item, lambda p, b, ch: batch.synthetic_chapter(self.c.structures[p], b, ch))
        pair["targetVerses"][0]["text"] = PRIVATE
        save(self.pairs / (item["planId"] + ".json"), pair)

    def path(self, directory, i=0):
        return directory / (self.items[i]["planId"] + ".json")

    def invoke(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            try:
                status = cli.main(["--manifest", str(self.manifest), "--directory", str(self.pairs), *map(str, args)])
            except SystemExit as exc:
                status = exc.code
        self.assertNotIn(PRIVATE, out.getvalue() + err.getvalue())
        self.assertEqual(status, code, err.getvalue())
        if code == 1:
            self.assertFalse(out.getvalue())
            self.assertTrue(err.getvalue())
            return
        self.assertFalse(err.getvalue())
        return json.loads(out.getvalue())

    def respond(self):
        result = self.invoke("--prepare", self.packets)
        self.assertEqual(result["counts"], {"prepared": 4})
        for i, row in enumerate(result["items"]):
            path = self.path(self.packets, i)
            packet = json.loads(path.read_text())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertEqual(packet["targetVerses"][0]["text"], PRIVATE)
            self.assertEqual(packet["planId"], self.items[i]["planId"])
            self.assertEqual(packet["packetId"], row["packetId"])
            for directory, confidence in ((self.a, 92), (self.b, 85)):
                rows = [{"source": v["ref"], "targets": [v["ref"]], "kind": "exact",
                         "confidence": confidence, "adjacentCheck": "verified", "boundaryCheck": "verified",
                         "extra": PRIVATE} for v in packet["targetVerses"]]
                save(self.path(directory, i), {"packetId": packet["packetId"], "alignments": rows, "extra": PRIVATE})

    def test_scheduled_batch_consensus_is_structural_only(self):
        self.respond()
        with patch.object(cli, "write_packet") as write:
            result = self.invoke("--responses", self.a, self.b)
            write.assert_not_called()
        self.assertEqual(result["counts"], {"consensus": 4, "dispute": 0, "missing": 0, "invalid": 0})
        row = result["items"][0]
        self.assertEqual(row["decision"], "consensus")
        self.assertEqual(row["alignments"][0], {"source": "AAA 1:1", "targets": ["AAA 1:1"], "kind": "exact"})
        self.assertEqual(row["reviewChecks"][0]["workerB"]["confidence"], 85)
        self.assertEqual(row["rubricVersion"], 2)
        self.assertNotIn("tier", row)

    def test_single_candidate_rejects_out_of_window_claim_without_echoing_it(self):
        self.respond()
        save(self.manifest, {"items": self.items[:1]})
        path = self.path(self.a)
        answer = json.loads(path.read_text())
        answer["alignments"][0].update(kind="renumbered", targets=["ZZZ 99:88"])
        save(path, answer)
        result = self.invoke("--responses", self.a, self.b, code=2)
        self.assertEqual(result["counts"]["invalid"], 1)
        self.assertNotIn("ZZZ 99:88", json.dumps(result))

    def test_conflicts_are_per_edition_and_include_parts_and_identity_claims(self):
        def claim(name, ref, profile="x"):
            return {"profile": profile, "planId": name, "decision": "consensus",
                    "alignments": [{"targets": [ref]}]}

        first = claim("a", "AAA 1:2a")
        second = claim("b", "AAA 1:2b")
        other = claim("c", "AAA 1:2", "y")
        rows = [first, second, other]
        self.assertFalse(cli.conflicting_plans(rows))
        self.assertEqual(cli.conflicting_plans(rows + [claim("d", "AAA 1:2a")]), {"a", "d"})
        self.assertEqual(cli.conflicting_plans(rows + [claim("e", "AAA 1:2")]), {"a", "b", "e"})

    def test_two_valid_chapters_cannot_claim_the_same_anchor(self):
        base = {"id": "eng", "maxVerses": {"AAA": [1, 1]}}
        profiles = list(self.c.profiles.values())[:2]
        for p in profiles:
            p["fingerprint"] = compute_fingerprint(base["maxVerses"])
        profiles[1].pop("omissions")
        profiles[1]["mappingOverrides"] = [
            {"source": "AAA 1:1", "target": "AAA 2:1", "kind": "renumber"},
            {"source": "AAA 2:1", "target": "AAA 1:1", "kind": "renumber"},
        ]
        self.c = plan.Campaign(profiles, {"eng": base},
                              [{"id": i, "books": ["AAA"]} for i in (1, 2)], {}, {})
        self.items = list(self.c.items())
        save(self.manifest, {"items": self.items})
        for item in self.items:
            self.make_pair(item)
        with patch.object(plan.Campaign, "load", return_value=self.c):
            result = self.invoke("--prepare", self.packets)
            for i, row in enumerate(result["items"]):
                alignment = {"source": f"AAA {row['chapter']}:1", "targets": ["AAA 1:1"],
                             "kind": "exact" if row["chapter"] == 1 else "renumbered",
                             "confidence": 98, "adjacentCheck": "verified", "boundaryCheck": "verified"}
                for directory in (self.a, self.b):
                    save(self.path(directory, i), {"packetId": row["packetId"], "alignments": [alignment]})
            report = self.invoke("--responses", self.a, self.b, code=2)
        self.assertEqual(report["counts"]["conflict"], 2)
        self.assertEqual(report["counts"]["consensus"], 0)
        self.assertTrue(all(r["decision"] == "conflict" for r in report["items"]))

    def test_concurrent_publication_does_not_clobber_the_first_writer(self):
        def race(path, packet, **kwargs):
            path.parent.mkdir(exist_ok=True)
            path.write_text(PRIVATE)
            witness_packets.write_packet(path, packet, **kwargs)

        with patch.object(cli, "write_packet", side_effect=race):
            self.invoke("--prepare", self.packets, code=1)
        self.assertEqual(list(self.packets.iterdir()), [self.path(self.packets)])
        self.assertEqual(self.path(self.packets).read_text(), PRIVATE)

    def test_dispute_missing_and_rejected_coverage_are_counted_separately(self):
        self.respond()
        unsure = json.loads(self.path(self.a, 1).read_text())
        unsure["alignments"][0]["boundaryCheck"] = "insufficient_context"
        save(self.path(self.a, 1), unsure)
        self.path(self.b, 2).unlink()
        invalid = json.loads(self.path(self.b, 3).read_text())
        invalid["alignments"].pop()
        save(self.path(self.b, 3), invalid)
        result = self.invoke("--responses", self.a, self.b, code=2)
        self.assertEqual(result["counts"], {"consensus": 1, "dispute": 1, "missing": 1, "invalid": 1})
        self.assertEqual(result["items"][1]["disputeCount"], 1)
        self.assertEqual(result["items"][2]["missingWorkers"], ["B"])
        self.assertNotIn("workerBErrors", result["items"][3])

    def test_binds_answers_to_rebuilt_packets_and_rejects_duplicate_fields(self):
        self.respond()
        pair = json.loads(self.path(self.pairs).read_text())
        pair["anchorVerses"][0]["text"] = "changed"
        save(self.path(self.pairs), pair)
        path = self.path(self.b, 1)
        path.write_text(path.read_text().replace('"confidence":', '"confidence": 50, "confidence":'))
        path = self.path(self.b, 2)
        save(path, {**json.loads(path.read_text()), "planId": PRIVATE})
        path = self.path(self.b, 3)
        save(path, {**json.loads(path.read_text()), "packetId": PRIVATE})
        result = self.invoke("--responses", self.a, self.b, code=2)
        self.assertEqual(result["counts"]["invalid"], 4)

    def test_revalidates_schedule_and_limits_unscheduled_subsets(self):
        items = list(self.c.items())
        for manifest in ({"items": []}, {"items": items}, {"items": [items[0]] * 2},
                         {**self.page, "schedule": {**self.page["schedule"], "id": PRIVATE}}):
            save(self.manifest, manifest)
            with patch.object(batch, "prepare_pair") as prepare:
                self.invoke("--prepare", self.packets, code=1)
                prepare.assert_not_called()
        self.manifest.write_text('{"items": [], "items": ' + json.dumps(self.items) + '}')
        self.invoke("--prepare", self.packets, code=1)
        for item in items[:25]:
            self.make_pair(item)
        save(self.manifest, {"items": items[:25]})
        self.assertEqual(self.invoke("--prepare", self.packets)["counts"]["prepared"], 25)

    def test_last_pair_failure_never_publishes_partial_batch(self):
        path = self.path(self.pairs, -1)
        original = path.read_text()
        pair = json.loads(original)
        del pair["planId"]
        for bad in (json.dumps(pair), json.dumps({**pair, "planId": PRIVATE}),
                    original.replace('"ref":', '"ref": "x", "ref":'), original.replace("AAA 1:3", PRIVATE)):
            path.write_text(bad)
            self.invoke("--prepare", self.packets, code=1)
            self.invoke("--responses", self.a, self.b, code=1)
            self.assertFalse(self.packets.exists())

    def test_protects_inputs_and_all_existing_destinations(self):
        self.invoke("--prepare", self.pairs, code=1)
        self.packets.mkdir()
        last = self.path(self.packets, -1)
        last.write_text(PRIVATE)
        self.invoke("--prepare", self.packets, code=1)
        self.assertEqual(list(self.packets.iterdir()), [last])
        self.assertEqual(last.read_text(), PRIVATE)
        last.unlink()
        os.link(self.manifest, last)
        self.invoke("--prepare", self.packets, code=1)
        self.assertEqual(json.loads(self.manifest.read_text()), self.page)

    def test_rejects_escapes_and_shared_responses_including_hard_links(self):
        escape = self.pairs.parent / "escape"
        escape.symlink_to(self.root, target_is_directory=True)
        self.invoke("--prepare", escape, code=1)
        self.invoke("--responses", self.a, escape, code=1)
        self.invoke("--responses", self.a, self.a, code=1)
        self.invoke("--responses", self.a, self.pairs, code=1)
        self.invoke("--responses", self.a, self.path(self.pairs), code=1)
        self.respond()
        self.path(self.b).unlink()
        for other in (self.path(self.a), self.path(self.a, 3), self.manifest):
            os.link(other, self.path(self.b))
            self.invoke("--responses", self.a, self.b, code=1)
            self.path(self.b).unlink()
        self.path(self.b).symlink_to(self.path(self.a))
        self.invoke("--responses", self.a, self.b, code=1)
