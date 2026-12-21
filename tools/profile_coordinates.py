"""Shared coordinate checks for registry profiles and prepared swarm rules."""

from __future__ import annotations

from linkaverse.ref import expand_span_points, parse_span

VALID_RULE_KINDS = {"renumber", "parallel_range", "split", "merge", "partial", "cross_book"}
OMISSION_REASONS = {"textual_variant", "editorial", "untranslated", "canon"}


def checked_span(ref, maxima):
    """Check both endpoints and all intervening chapters before expansion."""
    if not isinstance(ref, str):
        raise ValueError("Expected a verse reference")
    span = parse_span(ref)
    counts = maxima.get(span.book, [])
    if (span.start_chapter < 1 or span.end_chapter > len(counts)
            or not all(counts[span.start_chapter - 1:span.end_chapter])
            or span.start_verse > counts[span.start_chapter - 1]
            or span.end_verse > counts[span.end_chapter - 1]):
        raise ValueError(f"Outside chapter bounds: {span.format()}")
    points = expand_span_points(span, maxima)
    if not points or points[0] != span.start_point or points[-1] != span.end_point:
        raise ValueError(f"Resolver would lose a span endpoint: {span.format()}")
    return span, points


def checked_mapping(rule, source, parent):
    kind = rule.get("kind")
    if not isinstance(kind, str) or kind not in VALID_RULE_KINDS:
        raise ValueError(f"Unsupported mapping kind: {kind!r}")
    src, left = checked_span(rule.get("source"), source)
    dst, right = checked_span(rule.get("target"), parent)
    if len(left) != len(right):
        if min(len(left), len(right)) != 1:
            raise ValueError("Resolver cannot index unequal many-to-many spans")
        if kind in ("parallel_range", "renumber"):
            raise ValueError("Unequal spans require an explicit non-bijective relation")
    if src.book != dst.book and kind != "cross_book":
        raise ValueError("A mapping between books requires cross_book")
    return src, dst, left, right


def _claim(index, points, label):
    """Allow distinct parts but not competing claims to a whole verse."""
    for point in points:
        parts = index.setdefault((point.book, point.chapter, point.verse), set())
        if parts and (point.part is None or None in parts or point.part in parts):
            raise ValueError(f"Overlapping {label} at {point.format()}")
        parts.add(point.part)


def validate_coordinates(profile, source, parent):
    """Keep edition-side and parent-side claims separate, as the resolver does."""
    source_claims, inverse_claims = {}, {}
    omissions = profile.get("omissions", [])
    mappings = profile.get("mappingOverrides", [])
    if not isinstance(omissions, list) or not isinstance(mappings, list):
        raise ValueError("omissions and mappingOverrides must be arrays")
    for i, omission in enumerate(omissions):
        try:
            if (not isinstance(omission, dict) or not isinstance(omission.get("reason"), str)
                    or omission["reason"] not in OMISSION_REASONS):
                raise ValueError("Invalid omission reason")
            if not isinstance(omission.get("inFootnote", False), bool):
                raise ValueError("inFootnote must be a boolean")
            span, points = checked_span(omission.get("ref"), source)
            # Resolvers look up the printed reference by its canonical string.
            if not span.is_single_verse or omission["ref"] != span.format():
                raise ValueError("An omission must identify a single canonical verse")
            _claim(source_claims, points, "omissions")
            if "fallbackAnchor" in omission:
                checked_span(omission["fallbackAnchor"], source)
        except ValueError as exc:
            raise ValueError(f"omissions[{i}]: {exc}") from exc
    if omissions:
        # Bridges may coexist with explicit mappings, but not with a missing marker.
        for ref in profile.get("bridges", []):
            _, points = checked_span(ref, source)
            if any((p.book, p.chapter, p.verse) in source_claims for p in points):
                raise ValueError(f"Printed bridge includes an omitted verse: {ref}")
    for i, rule in enumerate(mappings):
        try:
            if not isinstance(rule, dict):
                raise ValueError("Expected a mapping object")
            _, _, left, right = checked_mapping(rule, source, parent)
            _claim(source_claims, left, "source positions")
            _claim(inverse_claims, right, "parent positions")
        except ValueError as exc:
            raise ValueError(f"mappingOverrides[{i}]: {exc}") from exc
