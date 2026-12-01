"""Reference parsing and formatting for USFM-style Bible coordinates."""

from __future__ import annotations

import re

from .model import VersePoint, VerseSpan

SPAN_RE = re.compile(
    r"^(?P<book>[A-Z0-9]{3})\s+"
    r"(?P<ch1>\d+):(?P<v1>\d+)(?P<p1>[a-z]+)?"
    r"(?:-(?:(?P<ch2>\d+):)?(?P<v2>\d+)(?P<p2>[a-z]+)?)?$"
)


def parse_span(raw: str) -> VerseSpan:
    text = raw.strip()
    m = SPAN_RE.match(text)
    if not m:
        raise ValueError(f"Invalid verse reference: {raw!r}")
    book = m.group("book")
    ch1 = int(m.group("ch1"))
    v1 = int(m.group("v1"))
    p1 = m.group("p1")
    if m.group("v2") is None:
        return VerseSpan(book, ch1, v1, ch1, v1, p1, p1)
    ch2 = int(m.group("ch2")) if m.group("ch2") else ch1
    v2 = int(m.group("v2"))
    p2 = m.group("p2")
    if (ch2, v2) < (ch1, v1) or ((ch1, v1) == (ch2, v2) and p1 and p2 and p2 < p1):
        raise ValueError(f"Reversed verse range: {raw!r}")
    return VerseSpan(book, ch1, v1, ch2, v2, p1, p2)


def parse_point(raw: str) -> VersePoint:
    span = parse_span(raw)
    if not span.is_single_verse:
        raise ValueError(f"Expected single verse point, got range: {raw!r}")
    return span.start_point


def format_point(point: VersePoint) -> str:
    return point.format()


def format_span(span: VerseSpan) -> str:
    return span.format()


def expand_span_points(
    span: VerseSpan,
    max_verses: dict[str, list[int]] | None = None,
) -> list[VersePoint]:
    """Expand a VerseSpan into ordered VersePoints."""
    if span.is_single_verse:
        return [span.start_point]
    if span.start_chapter == span.end_chapter:
        points: list[VersePoint] = []
        for v in range(span.start_verse, span.end_verse + 1):
            part = None
            if v == span.start_verse:
                part = span.start_part
            elif v == span.end_verse:
                part = span.end_part
            points.append(VersePoint(span.book, span.start_chapter, v, part))
        return points
    if not max_verses or span.book not in max_verses:
        raise ValueError(
            f"Cannot expand cross-chapter range {span.format()!r} without maxVerses for {span.book}"
        )
    book_chaps = max_verses[span.book]
    points = []
    for ch in range(span.start_chapter, span.end_chapter + 1):
        ch_max = book_chaps[ch - 1]
        v_start = span.start_verse if ch == span.start_chapter else 1
        v_end = span.end_verse if ch == span.end_chapter else ch_max
        for v in range(v_start, v_end + 1):
            part = None
            if ch == span.start_chapter and v == span.start_verse:
                part = span.start_part
            elif ch == span.end_chapter and v == span.end_verse:
                part = span.end_part
            points.append(VersePoint(span.book, ch, v, part))
    return points


def coalesce_points(points: list[VersePoint]) -> tuple[VerseSpan, ...]:
    """Coalesce contiguous same-chapter points without sub-verse parts into ranges."""
    if not points:
        return ()
    # Deduplicate while preserving order
    deduped: list[VersePoint] = []
    seen: set[VersePoint] = set()
    for p in points:
        if p not in seen:
            seen.add(p)
            deduped.append(p)

    spans: list[VerseSpan] = []
    cur_start = deduped[0]
    cur_end = deduped[0]
    for nxt in deduped[1:]:
        can_merge = (
            nxt.book == cur_end.book
            and nxt.chapter == cur_end.chapter
            and nxt.verse == cur_end.verse + 1
            and cur_start.part is None
            and cur_end.part is None
            and nxt.part is None
        )
        if can_merge:
            cur_end = nxt
        else:
            spans.append(
                VerseSpan(
                    cur_start.book,
                    cur_start.chapter,
                    cur_start.verse,
                    cur_end.chapter,
                    cur_end.verse,
                    cur_start.part,
                    cur_end.part,
                )
            )
            cur_start = nxt
            cur_end = nxt
    spans.append(
        VerseSpan(
            cur_start.book,
            cur_start.chapter,
            cur_start.verse,
            cur_end.chapter,
            cur_end.verse,
            cur_start.part,
            cur_end.part,
        )
    )
    return tuple(spans)
