"""Candidate selection, stale assignments and private comparison preflight."""

import json
import os
import subprocess
import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/swarm"))
import review_batch as batch
import review_plan as plan
from profile_counts import compute_fingerprint
from witness_packets import write_packet


BASE = {"id": "eng", "maxVerses": {"AAA": [4, 3]}}


def edition(bid, lang="en", **extra):
    profile = {"id": f"yvp-{bid}-demo", "externalIds": {"youversion": bid}, "language": lang,
               "baseScheme": "eng", "canon": {"type": "custom", "books": ["AAA"]}, **extra}
    structure = plan.edition_structure(profile, BASE)
    profile.setdefault("fingerprint", compute_fingerprint(structure["maxVerses"]))
    return profile


def campaign(*profiles, disputes=None, reviews=None, exclude=()):
    catalog = [{"id": plan.edition_id(p), "books": ["AAA"]} for p in profiles if plan.edition_id(p) not in exclude]
    return plan.Campaign(profiles, {"eng": BASE}, catalog, reviews or {}, disputes or {})


def target(bid=8):
    return edition(bid, "fr", bridges=["AAA 1:1-2"],
                   omissions=[{"ref": "AAA 1:3", "reason": "editorial"}])


class CandidateTest(unittest.TestCase):
    def test_anchor_ranking_is_stable_and_skips_foreign_claims(self):
        candidates = [
            edition(1, "fr", unmapped=[{"ref": "AAA"}]),
            edition(2, "fr", mappingOverrides=[{"source": "AAA 2:1", "target": "AAA 1:1", "kind": "renumber"}]),
            edition(3, "fr", fingerprint="sha256:" + "0" * 64),
            edition(4, "fr"), edition(5, "fr"), edition(6, "fr"), edition(7), target(),
            edition(9, "fr"), edition(10, "fr"),
        ]
        def first(group):
            c = campaign(*group, disputes={("yvp-4-demo", "AAA", 1): {"AAA 1:1"}}, exclude={5})
            return next(c.items(profile="yvp-8-demo"))
        row = first(candidates)
        self.assertEqual(row, first(reversed(candidates)))
        self.assertEqual(row["anchorBibleId"], 6)
        self.assertEqual(row["targetMarkerCount"], 2)
        self.assertEqual(row["anchorMaxima"], [4])
        other = first([target(), edition(12), edition(1, "de")])
        self.assertEqual(other["anchorBibleId"], 12)
        self.assertNotEqual(other["planId"], row["planId"])

    def test_hold_reasons_and_review_precedence(self):
        source = target()
        drift = {**source, "fingerprint": "sha256:" + "0" * 64}
        key = source["id"], "AAA", 1
        for c, status in (
            (campaign(source, edition(3, maxVerseOverrides={"AAA": {"1": 2}})), "noPlainAnchor"),
            (campaign(source, edition(3, bridges=["AAA 1:1-2"])), "noPlainAnchor"),
            (campaign(source, edition(3), exclude={8}), "outsideCatalog"),
            (campaign(drift, edition(3)), "indexDrift"),
            (campaign(drift, disputes={key: {"AAA 1:1"}}), "humanReview"),
            (campaign(edition(8, maxVerseOverrides={"AAA": {"1": 0}})), "sourceGap"),
        ):
            item = next(c.items(profile=source["id"]))
            self.assertEqual(item["status"], status)
            self.assertNotIn("planId", item)
        sig = next(campaign(source).items())["chapterSignature"]
        self.assertFalse(list(campaign(source, reviews={key: sig}).items()))

    def test_anchor_gap_requires_registered_whole_coverage(self):
        for ref, kind, status in (("AAA 3:1", "renumber", "manualWindow"),
                                  ("AAA 3:1-2", "partial", "manualWindow"),
                                  ("AAA 3:1-2", "parallel_range", "candidate")):
            p = edition(8, maxVerseOverrides={"AAA": {"3": 2}},
                        mappingOverrides=[{"source": ref, "target": "AAA 2:2-3", "kind": kind}])
            row = next(campaign(p, edition(1)).items())
            self.assertEqual(row["route"], "anchorGap")
            self.assertEqual(row["status"], status)
            if status == "candidate":
                self.assertEqual(row["anchorChapters"], [2])

    def test_reject_incomplete_neighbor_and_keep_totals_before_limit(self):
        rule = {"source": "AAA 1:4", "target": "AAA 1:4-2:1", "kind": "split"}
        p = edition(8, mappingOverrides=[rule])
        c = campaign(p, edition(1, unmapped=[{"ref": "AAA 2"}]), edition(4), target(9))
        item = next(c.items(profile=p["id"]))
        self.assertEqual((item["anchorBibleId"], item["anchorChapters"]), (4, [1, 2]))
        stats = plan.report(c.items(), status="candidate", limit=1)
        self.assertEqual(len(stats["items"]), 1)
        self.assertEqual(stats["byStatus"], {"candidate": 2})
        self.assertEqual(stats["candidateAnchorMarkers"], 11)
        self.assertEqual(stats["candidateTargetMarkers"], 6)
        shards = [list(c.items(shard=(n, 3))) for n in range(1, 4)]
        self.assertCountEqual(sum(shards, []), list(c.items()))


class ScheduleTest(unittest.TestCase):
    def test_grouped_windows_cover_every_candidate_once_and_exclude_holds(self):
        c = campaign(edition(1), *(target(i) for i in range(10, 15)))
        rows = list(c.items())
        for i in (1, 3):
            rows[i] = {**rows[i], "anchorChapters": [2], "anchorMaxima": [3]}
        with patch.object(c, "items", return_value=[*rows, {"status": "sourceGap"}]):
            pages = [plan.schedule(c, n, size=2) for n in (1, 2, 3)]
        self.assertEqual(len({p["schedule"]["id"] for p in pages}), 1)
        self.assertEqual([len(p["items"]) for p in pages], [2, 2, 1])
        self.assertCountEqual([r for p in pages for r in p["items"]], rows)
        meta = pages[0]["schedule"]
        self.assertEqual(meta["count"], 3)
        self.assertEqual(meta["order"], "sharedAnchor")
        self.assertEqual(meta["scheduledChapterReads"], sum(p["schedule"]["batchChapterReads"] for p in pages))
        self.assertLess(meta["scheduledChapterReads"], meta["triageChapterReads"])
        self.assertEqual(pages[0]["byStatus"], {"candidate": 5, "sourceGap": 1})

    def test_stale_even_if_only_a_later_page_disappears(self):
        c = campaign(edition(1), target(8), target(9))
        first = plan.schedule(c, 1, size=1)
        self.assertEqual(first["schedule"]["order"], "triage")
        second = plan.schedule(c, 2, size=1, expected=first["schedule"]["id"])
        reviewed, = second["items"]
        key = reviewed["profile"], reviewed["book"], reviewed["chapter"]
        updated = campaign(edition(1), target(8), target(9), reviews={key: reviewed["chapterSignature"]})
        self.assertEqual(plan.schedule(updated, 1, size=1)["items"], first["items"])
        with self.assertRaisesRegex(ValueError, "Stale schedule"):
            batch.select(updated, first)
        with self.assertRaisesRegex(ValueError, "Stale schedule"):
            plan.schedule(c, 1, size=2, expected=first["schedule"]["id"])

    def test_scope_bounds_and_manifest_edits_fail_closed(self):
        c = campaign(edition(1), target(), target(9))
        page = plan.schedule(c, 1, profile=target()["id"])
        self.assertEqual(batch.select(c, page), page["items"])
        for args in ({"size": 0}, {"size": 26}, {"size": True}, {"shard": (2, 1)},
                     {"shard": (True, 1)}, {"shard": (1, 2), "profile": target()["id"]}):
            with self.assertRaises(ValueError):
                plan.schedule(c, 1, **args)
        for n in (0, -1, 2, True):
            with self.assertRaises(ValueError):
                plan.schedule(c, n)
        full = plan.schedule(c, 1)
        for edit in ({"schedule": None}, {"schedule": {}}, {"items": full["items"][::-1]},
                     {"items": full["items"][:1]}, {"schedule": {**full["schedule"], "size": 25.0}},
                     {"schedule": {**full["schedule"], "batchChapterReads": 1}}):
            with self.assertRaises(ValueError):
                batch.select(c, {**full, **edit})


class ReviewBatchTest(unittest.TestCase):
    def setUp(self):
        self.c = campaign(edition(1), target(), target(9))
        self.items = list(self.c.items())
        cache = ROOT / ".cache"
        cache.mkdir(exist_ok=True)
        tmp = TemporaryDirectory(dir=cache)
        self.addCleanup(tmp.cleanup)
        self.directory = Path(tmp.name)

    def test_rehearsal_is_offline_and_never_saves_a_pair(self):
        with patch.object(batch, "fetch_chapters") as fetch, patch.object(batch, "write_packet") as write:
            stats = batch.run(self.c, self.items, mode="rehearse")
            fetch.assert_not_called()
            write.assert_not_called()
        self.assertEqual(stats["pairs"], 2)
        self.assertEqual((stats["targetMarkers"], stats["anchorMarkers"]), (4, 8))

    def test_manifest_revalidated_before_first_request(self):
        self.assertEqual(batch.select(self.c, {"items": self.items}), self.items)
        first, second = self.items
        for invalid in (first, {**second, "anchorBibleId": 9}, {**second, "anchorMaxima": [4.0]},
                        {**second, "status": "sourceGap"}, {**second, "planId": "old"}, {}):
            with self.assertRaises(ValueError):
                batch.select(self.c, {"items": [first, invalid]})
        with patch.object(batch, "fetch_chapters") as fetch:
            for directory, items in ((ROOT, self.items), (self.directory, self.items * 30)):
                with self.assertRaises(ValueError):
                    batch.run(self.c, items, mode="fetch", directory=directory)
            fetch.assert_not_called()

    def test_fetch_deduplicates_anchor_and_resume_rechecks_private_pair(self):
        def mock_fetch(bid, book, chapters, key):
            return batch.synthetic_chapter(self.c.structures[f"yvp-{bid}-demo"], book, chapters[0])
        with patch.object(batch, "fetch_chapters", side_effect=mock_fetch) as fetch, \
                patch.dict(os.environ, YVP_APP_KEY="fixture"):
            stats = batch.run(self.c, self.items, mode="fetch", directory=self.directory)
            self.assertEqual(stats["chapterRequests"], 3)
            self.assertEqual(plan.schedule(self.c, 1)["schedule"]["batchChapterReads"], fetch.call_count)
            with self.assertRaisesRegex(ValueError, "already exists"):
                batch.run(self.c, self.items, mode="fetch", directory=self.directory)
            stats = batch.run(self.c, self.items, mode="fetch", directory=self.directory, resume=True)
            self.assertEqual(stats["reusedPairs"], 2)
            self.assertEqual(fetch.call_count, 3)
            path = self.directory / (self.items[0]["planId"] + ".json")
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            packet = json.loads(path.read_text())
            packet["anchorVerses"].pop()
            path.write_text(json.dumps(packet))
            with self.assertRaisesRegex(ValueError, "after 0 complete"):
                batch.run(self.c, self.items, mode="check", directory=self.directory)
            self.assertEqual(fetch.call_count, 3)

    def test_failure_does_not_publish_incomplete_or_private_diagnostics(self):
        with patch.object(batch, "fetch_chapters", side_effect=ValueError("private-input")), \
                patch.dict(os.environ, YVP_APP_KEY="fixture"):
            with self.assertRaises(ValueError) as error:
                batch.run(self.c, self.items, mode="fetch", directory=self.directory)
        self.assertNotIn("private-input", str(error.exception))
        self.assertFalse(list(self.directory.iterdir()))

    def test_check_pair_rejects_wrong_anchor_and_incomplete_window(self):
        item = self.items[0]
        pair = batch.make_pair(item, lambda p, b, ch: batch.synthetic_chapter(self.c.structures[p], b, ch))
        for changes in ({"anchorBibleId": 2}, {"anchorBibleId": True}, {"anchorChapters": [1.0]},
                        {"anchorBook": "BBB"}, {"anchorChapters": [1, 2]},
                        {"chapters": [2]}, {"planId": "stale"}, {"anchorVerses": pair["anchorVerses"][:-1]}):
            with self.assertRaises(ValueError):
                batch.preflight(self.c, item, {**pair, **changes})
        altered = deepcopy(pair)
        altered["targetVerses"][1]["ref"] = "AAA 1:3"
        with self.assertRaisesRegex(ValueError, "Target markers"):
            batch.preflight(self.c, item, altered)

    def test_planned_pair_is_rechecked_and_bound_by_real_pilot(self):
        c = plan.Campaign.load()
        item = next(c.items(profile="yvp-83-jcb", chapter=("PSA", 123)))
        pair = batch.make_pair(item, lambda p, b, ch: batch.synthetic_chapter(c.structures[p], b, ch))
        summary = batch.preflight(c, item, pair)
        path, out = self.directory / "pair.json", self.directory / "work.json"
        write_packet(path, pair)
        cmd = [sys.executable, str(ROOT / "tools/swarm/run_pilot.py"), "chapter", "--profile", item["profile"],
               "--chapter", "PSA.123", "--pair", path, "--prepare", out]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        worker = json.loads(out.read_text())
        self.assertEqual(worker["planId"], item["planId"])
        self.assertEqual(worker["packetId"], summary["packetId"])
        self.assertNotIn("mappingOverrides", worker)
        proc = subprocess.run([*cmd, "--expect-plan", "stale"], capture_output=True, text=True)
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("Stale", proc.stderr)
        self.assertEqual(json.loads(out.read_text()), worker)
