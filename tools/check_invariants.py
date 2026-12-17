#!/usr/bin/env python3
"""Audit structural edge deltas, range ordering, reversible results and three-runtime parity."""
import argparse
import json
import subprocess
import sys
from collections import Counter, defaultdict
from contextlib import ExitStack
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/yvp"))
from benchmark_profiles import LinkaverseEngine, edge_probes, expand_span_points, maximum, parse_span
from witness_order import load_cases

# Fixed common-passage fixtures, independent of the structural discovery set.
PASSAGES = ("GEN 1:1", "PSA 23:1-6", "JHN 3:16-17", "ROM 8:28", "1CO 13:4-7")


def corpus(engine, only):
    absent_books = set()
    for node_id, node in sorted(engine._nodes.items()):
        if only and node_id not in only:
            continue
        parent = node.parent_id
        for ref in PASSAGES:
            yield node_id, "org", ref
            if node_id != "org":
                yield "org", node_id, ref
        if parent is None:
            continue
        base = engine._nodes[parent].max_verses
        child = node.max_verses
        if node.profile:
            p = node.profile
            probes = edge_probes(p.omissions, p.bridges, p.mapping_overrides, p.max_verse_overrides, base, child)
            # An excluded book with no explicit inverse rule has the same absent-canon
            # outcome across all profiles of that parent. Check every point once per class
            # and a representative point for every other profile in the class.
            if p.canon_books is not None:
                for book in sorted(base.keys() - p.canon_books):
                    if (parent, book) in absent_books and not any(r.target.book == book for r in p.mapping_overrides):
                        yield parent, node_id, f"{book} 1:1"
                        continue
                    if not any(r.target.book == book for r in p.mapping_overrides):
                        absent_books.add((parent, book))
                    for ch, count in enumerate(base[book], 1):
                        for verse in range(1, count + 1):
                            yield parent, node_id, f"{book} {ch}:{verse}"
                        if count > 1:
                            yield parent, node_id, f"{book} {ch}:1-{count}"
        else:
            overrides = {book: {ch: maximum(child, book, ch)
                                for ch in range(1, max(len(child.get(book, [])), len(base.get(book, []))) + 1)}
                         for book in base.keys() | child.keys()}
            probes = edge_probes((), (), engine.schemes[node_id].mappings, overrides, base, child)
        for direction, ref in sorted(probes):
            yield (node_id, parent, ref) if direction == "fromProfile" else (parent, node_id, ref)
        # Printed omissions and bridges are edition-side labels too. Explicit rules
        # may shift their coordinates before reaching a common ancestor.
        if node.profile:
            for direction, ref in sorted(probes):
                if direction == "toProfile" and probes[direction, ref] & {"bridge", "omission"}:
                    span = parse_span(ref)
                    if span.start_chapter == span.end_chapter or span.end_chapter <= len(child.get(span.book, ())):
                        yield node_id, parent, ref
    for path in sorted((ROOT / "conformance/v1").glob("*.json")):
        for case in json.loads(path.read_text())["cases"]:
            if not only or case["source"] in only or case["target"] in only:
                yield case["source"], case["target"], case["sourceRef"]


def invalid_sources(engine, only):
    """Probe parent coordinates which cannot be supplied as profile inputs.

    Derive the gap from raw overrides, independently of runtime bounds helpers.
    A missing source book needs just one representative point per profile/book.
    """
    for pid, profile in sorted(engine.profiles.items()):
        if only and pid not in only:
            continue
        parent = profile.base_scheme
        base = engine.schemes[parent].max_verses
        if profile.canon_books is not None:
            for book in sorted(base.keys() - profile.canon_books):
                yield pid, parent, f"{book} 1:1"
        for book, changes in sorted(profile.max_verse_overrides.items()):
            for chapter, limit in sorted(changes.items()):
                for verse in range(limit + 1, maximum(base, book, chapter) + 1):
                    yield pid, parent, f"{book} {chapter}:{verse}"


def bijections(engine, only):
    """Derive unambiguous pairs from literal rules, independently of resolver index precedence."""
    for nid, node in sorted(engine._nodes.items()):
        if (only and nid not in only) or not node.parent_id:
            continue
        parent = node.parent_id
        rules = node.profile.mapping_overrides if node.profile else engine.schemes[nid].mappings
        forward, inverse = defaultdict(set), defaultdict(set)
        candidates = set()
        for rule in rules:
            left = expand_span_points(rule.source, node.max_verses)
            right = expand_span_points(rule.target, engine._nodes[parent].max_verses)
            pairs = zip(left, right) if len(left) == len(right) else ((a, b) for a in left for b in right)
            for a, b in pairs:
                forward[a].add(b)
                inverse[b].add(a)
                if len(left) == len(right) and rule.kind in {"renumber", "renumbered", "parallel_range", "cross_book"}:
                    candidates.add((a, b))
        for a, b in sorted(candidates, key=lambda pair: (pair[0].format(), pair[1].format())):
            if len(forward[a]) == len(inverse[b]) == 1:
                yield nid, parent, a.format(), b.format()


def payload(result):
    fb = result.fallback
    return [result.status, [s.format() for s in result.targets],
            [fb.ref, fb.kind, fb.in_footnote] if fb else None,
            [[h.from_id, h.to_id, h.ref] for h in result.hops]]


def ordered(spans, book_order):
    last = {}
    previous_rank = -1
    for span in spans:
        rank = book_order.get(span.book)
        if rank is not None:
            if rank < previous_rank:
                return False
            previous_rank = rank
        start = (span.start_chapter, span.start_verse, span.start_part or "")
        end = (span.end_chapter, span.end_verse, span.end_part or "")
        if end < start or (span.book in last and start <= last[span.book]):
            return False
        last[span.book] = end
    return True


def order_check(result, book_order, expected):
    """A newly sorted, shortened or otherwise altered witness sequence also fails."""
    monotone = ordered(result.targets, book_order)
    if expected is None:
        return None if monotone else "target-order"
    if monotone or result.fallback is not None or (result.status, result.targets) != expected:
        return "witness-order"
    return "verified"


def run(engine, only, output, *, strict_order=False):
    counts = Counter()
    failed = Counter()
    examples = []
    batch = []
    pins = load_cases(ROOT, engine)
    seen_pins = set()
    reviewed = Counter()
    book_order = {sid: {book: n for n, book in enumerate(node.max_verses)}
                  for sid, node in engine._nodes.items()}

    def failure(record):
        failed[record["check"]] += 1
        if len(examples) < 12:
            examples.append(record)
        if output:
            output.write(json.dumps(record) + "\n")

    with subprocess.Popen(["node", str(ROOT / "tools/check_invariants.mjs")],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as worker:
        def flush():
            worker.stdin.write(json.dumps(batch) + "\n")
            worker.stdin.flush()
            reply = worker.stdout.readline()
            if not reply:
                raise RuntimeError("Node parity worker stopped before replying")
            for item in json.loads(reply):
                failure(item)
            batch.clear()

        def resolve(src, dst, ref):
            try:
                r = engine.resolve(ref, src, dst)
            except Exception as exc:
                failure(dict(src=src, dst=dst, ref=ref, check="python-exception", error=str(exc)))
                r = None
            batch.append([src, dst, ref, payload(r) if r else None])
            if len(batch) >= 256:
                flush()
            return r

        try:
            for src, dst, ref in corpus(engine, only):
                key = src, dst, ref
                expected = pins.get(key)
                if expected is not None:
                    # A structural probe and its new conformance vector are one check.
                    if key in seen_pins:
                        continue
                    seen_pins.add(key)
                counts["forwardChecks"] += 1
                r = resolve(src, dst, ref)
                if r is None:
                    continue
                destination = engine._nodes[dst]
                for span in r.targets:
                    if not destination.in_bounds(span.start_point) or not destination.in_bounds(span.end_point):
                        failure(dict(src=src, dst=dst, ref=ref, check="target-bounds",
                                     target=span.format()))
                verdict = order_check(r, book_order[dst], expected)
                if verdict == "witness-order":
                    failure(dict(src=src, dst=dst, ref=ref, check="witness-order",
                                 status=r.status, targets=payload(r)[1], expectedStatus=expected[0],
                                 expectedTargets=[s.format() for s in expected[1]]))
                elif verdict == "verified":
                    reviewed[f"{src}->{dst}"] += 1
                if verdict == "target-order" or (strict_order and verdict == "verified"):
                    failure(dict(src=src, dst=dst, ref=ref, check="target-order", targets=payload(r)[1]))
                if r.status not in ("exact", "renumbered") or not r.targets:
                    continue
                back = []
                for span in r.targets:
                    reverse = resolve(dst, src, span.format())
                    counts["reverseResolutions"] += 1
                    if reverse is None or reverse.status not in ("exact", "renumbered"):
                        break
                    back.extend(reverse.targets)
                else:
                    counts["roundTrips"] += 1
                    table = engine._nodes[src].max_verses
                    points = [pt for span in back for pt in expand_span_points(span, table)]
                    if points != expand_span_points(parse_span(ref), table):
                        failure(dict(src=src, dst=dst, ref=ref, check="round-trip",
                                     targets=payload(r)[1], returned=[s.format() for s in back]))
            for src, dst, ref in invalid_sources(engine, only):
                counts["sourceBoundsChecks"] += 1
                result = resolve(src, dst, ref)
                if result and (result.status != "unmapped" or result.targets or result.fallback or result.hops):
                    failure(dict(src=src, dst=dst, ref=ref, check="source-bounds", actual=payload(result)))
            for src, dst, ref, target in bijections(engine, only):
                for a, b, inp, expected in ((src, dst, ref, target), (dst, src, target, ref)):
                    counts["declaredBijectionChecks"] += 1
                    result = resolve(a, b, inp)
                    if result and [s.format() for s in result.targets] != [expected]:
                        failure(dict(src=a, dst=b, ref=inp, check="declared-bijection",
                                     expected=expected, targets=payload(result)[1]))
            if batch:
                flush()
        finally:
            worker.stdin.close()
        if worker.wait():
            raise RuntimeError("Node parity worker exited unsuccessfully")
    counts["verifiedWitnessOrder"] = sum(reviewed.values())
    return {"checks": counts, "verifiedWitnessOrderByEdge": reviewed,
            "failures": failed, "examples": examples}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--node", action="append", help="Limit edges to a scheme or profile; repeatable")
    parser.add_argument("--failures", type=Path, help="Write every finding to a JSONL file")
    parser.add_argument("--strict-order", action="store_true",
                        help="Also report reviewed non-monotone sequences as target-order failures")
    args = parser.parse_args()
    engine = LinkaverseEngine.from_directories()
    if args.node and set(args.node) - set(engine.available_ids()):
        parser.error("Unknown scheme or profile")
    with ExitStack() as stack:
        output = stack.enter_context(args.failures.open("w")) if args.failures else None
        try:
            report = run(engine, set(args.node or ()), output, strict_order=args.strict_order)
        except (ValueError, OSError) as exc:
            parser.exit(1, f"Invariant check failed: {exc}\n")
    print(json.dumps(report, indent=2))
    return int(bool(report["failures"]))


if __name__ == "__main__":
    sys.exit(main())
