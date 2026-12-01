"""Select a divergent chapter, compare two independent workers and emit structural evidence."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parents[2]
PREFIX = r"[A-Z0-9]{3} [1-9][0-9]*:"
MARKER = re.compile(rf"({PREFIX})(0|[1-9][0-9]*)(?:-([1-9][0-9]*))?")
ANCHOR_REF = re.compile(rf"(?:{MARKER.pattern}|{PREFIX}[0-9]+[a-z]+)")


RUBRIC = {
    "version": 2,
    "instructions": [
        "Privately translate non-English blocks into English before comparing meaning. "
        "Never return translations, quotations, explanations or verse text.",
        "For each source marker compare the anchor candidate with its immediate same-chapter "
        "neighbors. Check for a one-verse offset even when the printed numbers match.",
        "Verify both ends of every alignment, including printed bridges and split or merged "
        "blocks. Inspect the preceding and following context where available. Keep targets "
        "in reading order. Mark insufficient context if a necessary boundary is outside the packet.",
        "Return source, targets, kind, integer confidence (0–100), adjacentCheck and boundaryCheck "
        "for every row. Use verified, ambiguous or insufficient_context for each check. "
        "Confidence measures your own certainty and cannot establish agreement.",
    ],
}
CHECK_RESULTS = {"verified", "ambiguous", "insufficient_context"}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def checked_verses(rows):
    seen = {}
    verses = []
    for row in rows:
        ref, text = row["ref"], row["text"]
        marker = MARKER.fullmatch(ref) if isinstance(ref, str) else None
        if not marker:
            raise ValueError("Invalid chapter or verse marker")
        prefix, first, last = marker.groups()
        low, high = int(first), int(last or first)
        if low <= seen.get(prefix, -1) or high < low:
            raise ValueError("Unordered or overlapping verse markers")
        seen[prefix] = high
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty verse block in the comparison window")
        verses.append({"ref": ref, "text": text})
    if not verses:
        raise ValueError("Empty comparison window")
    return verses


def prepare(pair, structure, base, book, chapter, prefilter, legacy=False):
    table = structure["maxVerses"].get(book, [])
    if not 1 <= chapter <= len(table) or table[chapter - 1] <= 0:
        raise ValueError("Chapter missing from target structure")
    prefix = f"{book} {chapter}:"
    target = [v for v in checked_verses(pair["targetVerses"]) if v["ref"].startswith(prefix)]
    expected = {prefix + str(n) for n in range(1, table[chapter - 1] + 1)}
    expected.difference_update(structure.get("skippedVerses", []))
    for bridge in structure.get("bridges", []):
        if bridge.startswith(prefix):
            marker = MARKER.fullmatch(bridge)
            if not marker or not marker[3] or not 1 <= int(marker[2]) < int(marker[3]) <= table[chapter - 1]:
                raise ValueError("Invalid bridge in chapter structure")
            expected.difference_update(prefix + str(n) for n in range(int(marker[2]), int(marker[3]) + 1))
            expected.add(bridge)
    if not target or {v["ref"] for v in target if v["ref"] != prefix + "0"} != expected:
        raise ValueError("Target markers differ from the supplied chapter structure")
    report = prefilter.prefilter_structure(structure, base)
    flag = next((row for row in report["flaggedChapters"]
                 if (row["book"], row["chapter"]) == (book, chapter)), None)
    if flag is None:
        return {"decision": "not_flagged", "book": book, "chapter": chapter}, None

    anchor = checked_verses(pair["anchorVerses"])
    packet = {"targetVerses": target, "anchorVerses": anchor, "flag": flag,
              "baseScheme": base["id"]}
    if not legacy:
        packet["rubric"] = RUBRIC
    for key in ("targetBibleId", "anchorBibleId"):
        if key in pair:
            if type(pair[key]) is not int or pair[key] <= 0:
                raise ValueError("Expected a positive numeric Bible ID")
            packet[key] = pair[key]
    data = json.dumps(packet, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
    packet["packetId"] = hashlib.sha256(data).hexdigest()
    return {"decision": "flagged", "packetId": packet["packetId"], "flag": flag,
            "targetCount": len(target), "anchorCount": len(anchor)}, packet


def compare(packet, answers, adjudicator):
    anchors = [v["ref"] for v in packet["anchorVerses"]]
    anchor_order = {ref: i for i, ref in enumerate(anchors)}
    for answer in answers:
        if not isinstance(answer, dict) or answer.get("packetId") != packet["packetId"]:
            raise ValueError("Worker response belongs to a different packet")
        # Reject malformed free text before it could be echoed by the adjudicator.
        if not isinstance(answer.get("alignments"), list):
            raise ValueError("Missing worker alignments")
        for row in answer["alignments"]:
            if not isinstance(row, dict) or not isinstance(row.get("source"), str) or not MARKER.fullmatch(row["source"]):
                raise ValueError("Invalid worker source coordinate")
            targets = row.get("targets")
            if not isinstance(targets, list) or not all(isinstance(t, str) and ANCHOR_REF.fullmatch(t) for t in targets):
                raise ValueError("Invalid worker target coordinates")
            kind = row.get("kind")
            if not isinstance(kind, str) or kind not in adjudicator.VALID_KINDS:
                raise ValueError("Invalid worker relation")
            if len(set(targets)) != len(targets):
                raise ValueError("Repeated anchor coordinate within one alignment")
            if kind == "split" and len(targets) < 2:
                raise ValueError("A split needs multiple anchor coordinates")
            if kind in ("exact", "renumbered", "merged") and len(targets) != 1:
                raise ValueError("Expected one anchor coordinate for this relation")
            if kind == "exact" and targets[0] != row["source"]:
                raise ValueError("Use renumbered for a one-to-one coordinate change")
            if "rubric" in packet:
                positions = [(anchor_order.get(ref.rstrip("abcdefghijklmnopqrstuvwxyz"), -1),
                              ref[len(ref.rstrip("abcdefghijklmnopqrstuvwxyz")):]) for ref in targets]
                if positions != sorted(positions):
                    raise ValueError("Worker range targets must follow anchor reading order")
                confidence = row.get("confidence")
                if type(confidence) is not int or not 0 <= confidence <= 100:
                    raise ValueError("Worker confidence must be an integer from 0 to 100")
                for key in ("adjacentCheck", "boundaryCheck"):
                    if row.get(key) not in CHECK_RESULTS:
                        raise ValueError(f"Invalid worker {key}")

    sources = [v["ref"] for v in packet["targetVerses"]]
    result = adjudicator.adjudicate(*answers, sources, anchors)
    if "rubric" not in packet or result["decision"] == "rejected_invalid_output":
        return result

    # Copy only validated coordinates, controlled check outcomes and scores into evidence.
    worker_rows = [{r["source"]: r for r in a["alignments"]} for a in answers]
    disputes = {d["source"]: d for d in result.get("disputes", [])}
    evidence = []
    for ref in sources:
        rows = [worker[ref] for worker in worker_rows]
        checks = [{k: row[k] for k in ("confidence", "adjacentCheck", "boundaryCheck")} for row in rows]
        evidence.append({"source": ref, "workerA": checks[0], "workerB": checks[1]})
        if any(c[key] != "verified" for c in checks for key in ("adjacentCheck", "boundaryCheck")):
            disputes[ref] = {
                "source": ref,
                "workerA": {k: rows[0][k] for k in ("targets", "kind")},
                "workerB": {k: rows[1][k] for k in ("targets", "kind")},
            }
    if disputes:
        result = {"decision": "dispute", "tier": None, "disputeCount": len(disputes),
                  "disputes": [disputes[ref] for ref in sources if ref in disputes]}
    result.update(rubricVersion=RUBRIC["version"], reviewChecks=evidence)
    return result


def cache_path(path):
    resolved = path.resolve()
    if (ROOT / ".cache").resolve() not in resolved.parents:
        raise ValueError("Files containing verse blocks must be under the repository .cache/")
    return resolved


def run_chapter(argv, prefilter, adjudicator):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", type=Path, required=True, help="Local verse-block JSON from fetch_chapter_pair.py")
    parser.add_argument("--structure", type=Path, required=True, help="Target maxVerses and skippedVerses JSON")
    parser.add_argument("--base", type=Path, required=True, help="Compiled base scheme JSON")
    parser.add_argument("--chapter", required=True, help="Target USFM chapter, e.g. PSA.147")
    parser.add_argument("--legacy-packet", action="store_true",
                        help="Replay a packet prepared before rubric v2 using its original digest")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--prepare", type=Path, help="Write a common packet for two independent workers under .cache/")
    mode.add_argument("--responses", type=Path, nargs=2, help="Adjudicate independent responses to the prepared packet")
    mode.add_argument("--workers", type=Path, nargs=2, help="Two executable model adapters, JSON on stdin/stdout")
    args = parser.parse_args(argv)
    match = re.fullmatch(r"([A-Z0-9]{3})\.([1-9][0-9]*)", args.chapter)
    if not match:
        parser.error("--chapter must be BOOK.NUMBER")
    try:
        pair_path = cache_path(args.pair)
        summary, packet = prepare(read(pair_path), read(args.structure), read(args.base),
                                  match[1], int(match[2]), prefilter, args.legacy_packet)
        if packet is not None and args.prepare:
            destination = cache_path(args.prepare)
            if destination in {pair_path, args.structure.resolve(), args.base.resolve()}:
                raise ValueError("Choose a packet destination distinct from the inputs")
            destination.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=destination.parent, delete=False) as temp:
                json.dump(packet, temp, ensure_ascii=False)
            Path(temp.name).replace(destination)
        elif packet is not None:
            paths = args.responses or args.workers
            if paths[0].samefile(paths[1]):
                raise ValueError("Supply separate responses or adapters for the two workers")
            if args.responses:
                answers = [read(p) for p in paths]
            else:
                answers = []
                for path in paths:
                    result = subprocess.run([str(path.resolve())], input=json.dumps(packet),
                                            text=True, capture_output=True, timeout=600, check=True)
                    answers.append(json.loads(result.stdout))
            summary.update(compare(packet, answers, adjudicator))
        print(json.dumps(summary, indent=2))
        return 0 if summary["decision"] in ("not_flagged", "flagged", "consensus") else 2
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"Pilot failed: {exc}", file=sys.stderr)
        return 1
