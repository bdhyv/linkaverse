"""Decode YVP printed coordinates consistently for probes and private comparisons."""

from __future__ import annotations

import re
from html.parser import HTMLParser


def _span(values: dict[str, str | None]) -> tuple[int, int]:
    # Bound range expansion even if the service returns an ID instead of a verse.
    match = re.fullmatch(r"([0-9]{1,4})(?:-([0-9]{1,4}))?", (values.get("v") or "").strip())
    if not match:
        raise ValueError("Missing or invalid verse marker")
    first, last = int(match[1]), int(match[2] or match[1])
    if "ev" in values:
        raw = (values["ev"] or "").strip()
        if not re.fullmatch("[0-9]{1,4}", raw) or (match[2] and int(raw) != last):
            raise ValueError("Conflicting verse bridge endpoints")
        last = int(raw)
    if last < first or (match[2] and last == first):
        raise ValueError("Reversed or empty verse bridge")
    return first, last


class _Passage(HTMLParser):
    def __init__(self, capture: bool):
        super().__init__(convert_charrefs=True)
        self.spans: list[tuple[int, int]] = []
        self.bracketed: set[int] = set()
        self.stack: list[str] = []
        self.label: list[str] = []
        # Structural probes do not collect the passage text.
        self.blocks: list[list[str]] | None = [[]] if capture else None

    def handle_starttag(self, tag, attrs):
        parent = self.stack[-1] if self.stack else None
        if parent in ("note", "label"):
            if tag == "span":
                self.stack.append(parent)
            return
        values = dict(attrs)
        classes = set((values.get("class") or "").split())
        roles = classes & {"yv-n", "yv-vlbl", "yv-v"}
        if tag != "span":
            if roles:
                raise ValueError("Unsupported passage marker element")
            return
        if len(values) != len(attrs) and any(
            sum(key == name for key, _ in attrs) > 1 for name in ("v", "ev", "class")
        ):
            raise ValueError("Duplicate verse marker attribute")
        if len(roles) > 1:
            raise ValueError("Conflicting passage marker classes")
        if "yv-n" in classes:
            self.stack.append("note")
        elif "yv-vlbl" in classes:
            self.stack.append("label")
            self.label = []
        else:
            self.stack.append("body")
            if "yv-v" not in classes:
                return
            span = _span(values)
            # A continued paragraph may reopen the same printed unit.
            if self.spans and self.spans[-1] == span:
                return
            if self.spans and self.spans[-1][1] >= span[0]:
                raise ValueError("Unordered or overlapping verse markers")
            self.spans.append(span)
            if self.blocks is not None:
                self.blocks.append([])

    def handle_endtag(self, tag):
        if tag != "span":
            return
        if not self.stack:
            raise ValueError("Unmatched passage span")
        kind = self.stack.pop()
        if kind == "label" and (not self.stack or self.stack[-1] != "label"):
            match = re.fullmatch(r"\[\s*([0-9]{1,4})\s*\]", "".join(self.label).strip())
            if match:
                self.bracketed.add(int(match[1]))
            self.label = []

    def handle_data(self, data):
        if self.cdata_elem in ("script", "style"):
            return
        kind = self.stack[-1] if self.stack else None
        if kind == "label":
            self.label.append(data)
        elif kind != "note" and self.blocks is not None:
            self.blocks[-1].append(data)


def _parse(html: str, *, capture: bool = False) -> _Passage:
    if not isinstance(html, str):
        raise ValueError("Expected passage markup")
    parser = _Passage(capture)
    try:
        parser.feed(html)
        # close() otherwise treats a truncated final start tag as body text.
        if "<" in parser.rawdata:
            raise ValueError("Incomplete passage markup")
        parser.close()
    except AssertionError:
        # HTMLParser can include raw input in errors on malformed declarations.
        raise ValueError("Invalid passage markup") from None
    if parser.stack or parser.cdata_elem:
        raise ValueError("Incomplete passage markup")
    if any(a != b and any(a <= v <= b for v in parser.bracketed) for a, b in parser.spans):
        raise ValueError("Bracketed verse conflicts with a printed bridge")
    return parser


def chapter_spans(html: str) -> list[tuple[int, int]]:
    """Boundary proofs require printed units, not bracketed placeholders."""
    passage = _parse(html)
    if passage.bracketed:
        raise ValueError("Bracketed labels cannot establish an uninterrupted boundary")
    return passage.spans


def parse_chapter_markers(html: str) -> tuple[set[int], set[int], list[str]]:
    """Return covered positions, bracketed labels and ordered bridge labels."""
    passage = _parse(html)
    covered = {n for a, b in passage.spans for n in range(a, b + 1)}
    bridges = [f"{a}-{b}" for a, b in passage.spans if a != b]
    return covered - passage.bracketed, passage.bracketed, bridges


def extract_verse_blocks(passage_html: str, book: str, chapter: int) -> list[dict[str, str]]:
    """Private comparison only. Notes and printed labels are never witness blocks."""
    passage = _parse(passage_html, capture=True)
    assert passage.blocks is not None
    prefix = f"{book} {chapter}:"
    verses = []
    preamble = " ".join(" ".join(passage.blocks[0]).split())
    if book == "PSA" and passage.spans and passage.spans[0][0] != 0 and preamble:
        verses.append({"ref": prefix + "0", "text": preamble})
    for (first, last), parts in zip(passage.spans, passage.blocks[1:]):
        if first in passage.bracketed:
            continue
        label = str(first) if first == last else f"{first}-{last}"
        verses.append({"ref": prefix + label, "text": " ".join(" ".join(parts).split())})
    return verses
