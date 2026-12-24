"""Select a divergent chapter, compare two independent workers and emit structural evidence."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
from witness_packets import MARKER, PREFIX, cache_path, checked_verses, expected_markers, write_packet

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


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def prepare(pair, structure, base, book, chapter, prefilter, legacy=False, context=None):
    if not isinstance(pair, dict):
        raise ValueError("Expected a chapter pair object")
    if "planId" in pair and not (context and context.get("planId")):
        raise ValueError("Planned pairs require a current registry plan")
    if context and "planId" in context:
        from swarm.review_plan import check_pair
        check_pair(context, pair)
    if "targetBibleId" in pair and pair["targetBibleId"] == pair.get("anchorBibleId"):
        raise ValueError("Comparison requires a distinct anchor Bible ID")
    if context:
        if pair.get("targetBibleId") != context["targetBibleId"]:
            raise ValueError("Pair target Bible ID does not match the registry profile")
        if "anchorBibleId" not in pair:
            raise ValueError("Registry checks require a distinct anchor Bible ID")
    prefix = f"{book} {chapter}:"
    if pair.get("book", book) != book:
        raise ValueError("Requested book differs from target packet")
    targets = checked_verses(pair["targetVerses"], book=book, chapters=pair.get("chapters"))
    target = [v for v in targets if v["ref"].startswith(prefix)]
    expected = expected_markers(structure, book, chapter)
    if [v["ref"] for v in target if v["ref"] != prefix + "0"] != expected:
        raise ValueError("Target markers differ from the supplied chapter structure")
    report = prefilter.prefilter_structure(structure, base)
    flag = next((row for row in report["flaggedChapters"]
                 if (row["book"], row["chapter"]) == (book, chapter)), None)
    if flag is None and context:
        # A rule-only change can need review even when the maxima agree.
        flag = {"book": book, "chapter": chapter, "targetMax": context["profileMaximum"],
                "baseMax": context["baseMaximum"], "reasons": ["registry_delta"]}
    if flag is None:
        return {"decision": "not_flagged", "book": book, "chapter": chapter}, None

    anchor = checked_verses(pair["anchorVerses"], book=pair.get("anchorBook", book),
                            chapters=pair.get("anchorChapters", pair.get("chapters")))
    packet = {"targetVerses": target, "anchorVerses": anchor, "flag": flag,
              "baseScheme": base["id"]}
    if context:
        packet["chapterSignature"] = context["chapterSignature"]
        if "planId" in context:
            packet["planId"] = context["planId"]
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
    if not isinstance(answers, (list, tuple)) or len(answers) != 2:
        raise ValueError("Expected exactly two worker responses")
    if "rubric" in packet and (not isinstance(packet["rubric"], dict)
                               or packet["rubric"].get("version") != RUBRIC["version"]):
        raise ValueError("Unsupported worker rubric")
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
                adjudicator.check_evidence(row)

    sources = [v["ref"] for v in packet["targetVerses"]]
    result = adjudicator.adjudicate(*answers, sources, anchors)
    if "rubric" in packet and "reviewChecks" in result:
        result["rubricVersion"] = packet["rubric"]["version"]
    return result


def run_chapter(argv, prefilter, adjudicator):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pair", type=Path, help="Local verse-block JSON from fetch_chapter_pair.py")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--structure", type=Path, help="Target maxVerses and skippedVerses JSON")
    source.add_argument("--profile", help="Use a registered YVP edition and its compiled base")
    parser.add_argument("--base", type=Path, help="Compiled base scheme JSON (required with --structure)")
    parser.add_argument("--expect-signature", help="Require the current triage chapterSignature for --profile")
    parser.add_argument("--expect-plan", help="Require this current planId and complete anchor window")
    parser.add_argument("--chapter", required=True, help="Target USFM chapter, e.g. PSA.147")
    parser.add_argument("--legacy-packet", action="store_true",
                        help="Replay a packet prepared before rubric v2 using its original digest")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inspect", action="store_true", help="Report registry markers and routing offline")
    mode.add_argument("--prepare", type=Path, help="Write a common packet for two independent workers under .cache/")
    mode.add_argument("--responses", type=Path, nargs=2, help="Adjudicate independent responses to the prepared packet")
    mode.add_argument("--workers", type=Path, nargs=2, help="Two executable model adapters, JSON on stdin/stdout")
    args = parser.parse_args(argv)
    match = re.fullmatch(r"([A-Z0-9]{3})\.([1-9][0-9]*)", args.chapter)
    if not match:
        parser.error("--chapter must be BOOK.NUMBER")
    if args.profile is not None:
        if args.base or args.legacy_packet:
            parser.error("--profile supplies its own base and requires the current rubric")
    elif not args.base or args.expect_signature is not None or args.inspect:
        parser.error("--structure requires --base; --inspect and --expect-signature require --profile")
    if args.inspect == bool(args.pair):
        parser.error("Supply --pair for comparison only, not for --inspect")
    if args.expect_plan is not None and (not args.profile or args.inspect):
        parser.error("--expect-plan needs --profile and a comparison pair")
    book, chapter = match[1], int(match[2])
    try:
        context = None
        if args.profile is not None:
            from swarm.registry_chapter import load_chapter
            structure, base, context = load_chapter(args.profile, book, chapter, args.expect_signature)
            if args.inspect:
                refs = expected_markers(structure, book, chapter) if context["profileMaximum"] else []
                print(json.dumps({**context, "targetMarkers": refs}, indent=2))
                return 0
            if context["route"] in ("sourceGap", "humanReview"):
                raise ValueError(f"Chapter requires {context['route']} triage, not automated comparison")
        else:
            structure, base = read(args.structure), read(args.base)
        pair_path = cache_path(args.pair)
        pair = adjudicator.load_response(pair_path.read_text(encoding="utf-8"))
        if args.expect_plan is not None or (isinstance(pair, dict) and "planId" in pair):
            from swarm.review_plan import current_plan
            if not context or not isinstance(pair, dict):
                raise ValueError("Planned pairs require --profile and a valid pair")
            digest = args.expect_plan if args.expect_plan is not None else pair["planId"]
            plan = current_plan(args.profile, book, chapter, digest)
            if context["chapterSignature"] != plan["chapterSignature"]:
                raise ValueError("Registry changed during plan lookup")
            context.update(plan)
        summary, packet = prepare(pair, structure, base, book, chapter, prefilter, args.legacy_packet, context)
        if context:
            summary.update(context, anchorBibleId=packet["anchorBibleId"])
        if packet is not None and args.prepare:
            destination = cache_path(args.prepare)
            if destination in {p.resolve() for p in (pair_path, args.structure, args.base) if p}:
                raise ValueError("Choose a packet destination distinct from the inputs")
            write_packet(destination, packet)
        elif packet is not None:
            paths = args.responses or args.workers
            if paths[0].samefile(paths[1]):
                raise ValueError("Supply separate responses or adapters for the two workers")
            if args.responses:
                answers = [adjudicator.load_response(p.read_text(encoding="utf-8")) for p in paths]
            else:
                answers = []
                for path in paths:
                    result = subprocess.run([str(path.resolve())], input=json.dumps(packet),
                                            text=True, capture_output=True, timeout=600, check=True)
                    answers.append(adjudicator.load_response(result.stdout))
            summary.update(compare(packet, answers, adjudicator))
        print(json.dumps(summary, indent=2))
        return 0 if summary["decision"] in ("not_flagged", "flagged", "consensus") else 2
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"Pilot failed: {exc}", file=sys.stderr)
        return 1
