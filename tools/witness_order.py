"""Evidence checks for the pinned, non-monotone range conformance cases."""

import json
from collections import defaultdict
from dataclasses import replace

from linkaverse.ref import expand_span_points, parse_span


def active_decision(record, child, parent, book):
    """A rejected alternative or a later appeal must not authorize a reversal."""
    subject = record["subject"]
    ruling = record.get("resolution", {})
    return (
        record["id"] == f"{child}/{book}-invariants"
        and (subject["target"], subject["anchor"], subject["book"]) == (child, parent, book)
        and record["status"] == record["decision"] == "wontfix_intentional"
        and record["history"][-1]["event"] == "wontfix_intentional"
        and ruling.get("actorType") == "human"
        and ruling.get("evidenceTier") in {"scholar_reviewed", "alignment_backed"}
        and any(
            alt["id"] == ruling.get("acceptedAlternativeId") and alt["outcome"] == "accepted"
            and "target-order" in alt.get("invariantWaiver", {}).get("checks", [])
            for alt in record["alternativesConsidered"]
        )
    )


def declared_sequence(engine, src, dst, ref):
    """Independently project one direct edge, never consulting the resolver indexes.

    Only equal-length literal pairs and unchanged neighbors are eligible. A
    whole source verse may address named parts, in part order (JER 49:34).
    More complex relations need separate review, not a generic order waiver.
    """
    source, target = engine._nodes[src], engine._nodes[dst]
    forward = source.parent_id == dst
    child = source if forward else target
    if not forward and target.parent_id != src:
        raise ValueError("Expected a single child/parent edge")
    rules = child.profile.mapping_overrides if child.profile else engine.schemes[child.node_id].mappings
    points = expand_span_points(parse_span(ref), source.max_verses)
    if not points or any(p.part or not source.in_bounds(p) for p in points):
        raise ValueError(f"Expected an in-bounds whole-verse range: {ref}")
    wanted = set(points)
    pairs = defaultdict(dict)
    partial = False
    for rule in rules:
        left, right = (rule.source, rule.target) if forward else (rule.target, rule.source)
        if left.book != points[0].book:
            continue
        starts = expand_span_points(left, source.max_verses)
        ends = expand_span_points(right, target.max_verses)
        for i, point in enumerate(starts):
            whole = replace(point, part=None)
            if whole not in wanted:
                continue
            if (len(starts) != len(ends) or point.part in pairs[whole]
                    or rule.kind not in {"parallel_range", "renumber", "partial", "cross_book"}):
                raise ValueError(f"Ambiguous rule for {point.format()}")
            pairs[whole][point.part] = ends[i]
            partial |= rule.kind == "partial"
    sequence = []
    for point in points:
        matches = pairs.get(point)
        if not matches:
            sequence.append(point)
        elif None in matches and len(matches) > 1:
            raise ValueError(f"Mixed whole and part rules for {point.format()}")
        else:
            sequence.extend(matches[part] for part in sorted(matches))
    return ("partial" if partial else "renumbered"), sequence


def load_cases(root, engine):
    """Pin both endpoint IDs, source range, status and complete ordered targets."""
    directory = root / "conformance/v1"
    cases = json.loads((directory / "witness-order.json").read_text())["cases"]
    # This case predates the suite and retains its original ID and location.
    legacy = json.loads((directory / "ethiopian-custom-bounds.json").read_text())["cases"]
    inherited = [c for c in legacy if c["id"] == "ethiopian-custom.inherited-exodus-21"]
    if len(inherited) != 1:
        raise ValueError("Expected one inherited Ethiopian Exodus witness case")
    cases.extend(inherited)
    decisions = {}
    pins = {}
    for case in cases:
        src, dst, ref = case["source"], case["target"], case["sourceRef"]
        child, parent = (src, dst) if engine._nodes[src].parent_id == dst else (dst, src)
        book = parse_span(ref).book
        if child in engine.profiles:
            # Profile overrides have their own evidence, not a base-scheme waiver.
            profile = engine.profiles[child]
            valid = book == "ROM" and any(
                rule.kind == "parallel_range" and rule.note
                and {rule.source.format(), rule.target.format()} == {"ROM 14:24-26", "ROM 16:25-27"}
                for rule in profile.mapping_overrides
            )
        else:
            path = root / "data/disputes" / child / f"{book}-invariants.json"
            if path not in decisions:
                decisions[path] = json.loads(path.read_text())
            valid = active_decision(decisions[path], child, parent, book)
        key = src, dst, ref
        if not valid or key in pins:
            raise ValueError(f"{case['id']}: missing active evidence or duplicate witness case")
        status, points = declared_sequence(engine, src, dst, ref)
        expected = case["expected"]
        targets = [parse_span(text) for text in expected["targets"]]
        expanded = [p for span in targets for p in expand_span_points(span, engine._nodes[dst].max_verses)]
        if (status != expected["status"] or points != expanded or len(set(points)) != len(points)
                or expected.get("fallbackRef") is not None):
            raise ValueError(f"{case['id']}: witness sequence conflicts with declared rules")
        pins[key] = (status, tuple(targets))
    return pins
