#!/usr/bin/env python3
"""Extract prefilter JSON from one local USFM/USX edition (one book per file).

Reads .usfm, .sfm and .usx files recursively. Only primary chapter and verse
numbers contribute to counts. A subverse counts toward its numbered verse.
Missing chapter slots are zero. Skipped verses are gaps from 1 to the largest
observed verse in a chapter; an unmarked ending cannot be inferred.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Iterator
from pathlib import Path


MARKER = re.compile(r"\\(\+?[a-z0-9-]+)(\*|(?=[\s\\]|$))")
ARGUMENT = re.compile(r"[ \t]*([^\s\\]*)")
# Notes, figures, alternative/published numbers and sidebars can themselves
# contain marker-like strings. Unlike a remark, they can cross line boundaries.
PAIRED = {"f", "fe", "ef", "x", "ex", "ref", "fig", "ca", "va", "vp", "cat"}
USX_IGNORED = {"note", "figure", "sidebar", "ref", "optbreak"}

# Bound expansion of dense chapter arrays, verse bridges and gap lists. This
# is an input-format limit, not a claim about the canon of an edition.
CHAPTER = re.compile(r"[1-9][0-9]{0,3}")
NUMBER = r"(0|[1-9][0-9]{0,3})([a-z]?)"
VERSE = re.compile(rf"{NUMBER}(?:-{NUMBER})?")


def usfm_markers(path: Path) -> Iterator[tuple[str, str]]:
    ends = []
    with path.open(encoding="utf-8-sig") as source:
        for lineno, line in enumerate(source, 1):
            for match in MARKER.finditer(line):
                name, star = match.groups()
                if ends and name + star == ends[-1]:
                    ends.pop()
                elif name == "rem" and not ends:
                    break
                elif not star and name.lstrip("+") in PAIRED:
                    ends.append(name + "*")
                elif name == "esb" and not star:
                    ends.append("esbe")
                elif ends:
                    continue
                elif (star and name.lstrip("+") in PAIRED) or name == "esbe":
                    raise ValueError(f"unexpected USFM closing marker at line {lineno}")
                elif name in {"id", "c", "v"} and not star:
                    yield name, ARGUMENT.match(line, match.end()).group(1)
                elif name in {"id", "c", "v"} or re.match(r"[cv]-?[0-9]", name):
                    raise ValueError(f"malformed USFM structural marker at line {lineno}")
    if ends:
        raise ValueError("unterminated USFM non-structural span")


def usx_markers(path: Path) -> Iterator[tuple[str, str]]:
    fields = {"book": ("id", "code"), "chapter": ("c", "number"), "verse": ("v", "number")}
    namespace = None
    ignored_depth = 0
    book = chapter = verse = None
    for event, element in ET.iterparse(path, events=("start", "end")):
        if event == "end":
            if ignored_depth:
                ignored_depth -= 1
            element.clear()
            continue
        ns, _, tag = element.tag.rpartition("}")
        if namespace is None:
            if tag != "usx":
                raise ValueError("expected a USX document")
            namespace = ns
        style = element.get("style", "")
        if (
            ignored_depth or ns != namespace or tag in USX_IGNORED
            or style in PAIRED or style in {"rem", "cp"}
        ):
            ignored_depth += 1
            continue
        if tag not in fields:
            continue

        # XML closing tags close the *element*, not the passage. USX 2
        # starts need no IDs. When present, USX 3 milestones must agree
        # with the primary coordinates, never supply a second numbering.
        sid, eid = element.get("sid"), element.get("eid")
        if eid is not None:
            expected = chapter if tag == "chapter" else verse
            if tag == "book" or sid is not None or eid != expected:
                raise ValueError(f"conflicting or unmatched USX {tag} end milestone")
            if tag == "chapter":
                chapter = None
            verse = None
            continue

        marker, attribute = fields[tag]
        value = element.get(attribute, "")
        if tag == "book":
            book = value
            expected = book
        elif tag == "chapter":
            chapter = expected = f"{book} {value}"
            verse = None
        else:
            if chapter is None:
                raise ValueError("verse outside an open USX chapter")
            verse = expected = f"{chapter}:{value}"
        if sid is not None and sid != expected:
            raise ValueError(f"conflicting USX {tag} start milestone")
        yield marker, value


def read_book(markers: Iterable[tuple[str, str]]):
    book = None
    chapter = None
    spans = {}
    bridges = set()
    for marker, value in markers:
        if marker == "id":
            if book is not None or not re.fullmatch(r"[A-Z0-9]{3}", value):
                raise ValueError("expected one three-character book ID per file")
            book = value
        elif marker == "c":
            if book is None or not CHAPTER.fullmatch(value):
                raise ValueError("expected a positive chapter number after the book ID")
            chapter = int(value)
            if chapter in spans:
                raise ValueError(f"repeated chapter {book} {chapter}")
            spans[chapter] = []
        elif marker == "v":
            if chapter is None:
                raise ValueError("verse before chapter")
            match = VERSE.fullmatch(value)
            if not match:
                raise ValueError(f"unsupported verse number in {book} {chapter}")
            first, start_part, last, end_part = match.groups()
            start, end = int(first), int(last or first)
            if last is None:
                end_part = start_part
            else:
                if end < start or (end == start and start_part > end_part):
                    raise ValueError(f"reversed verse range in {book} {chapter}")
                if end == start and (not start_part or start_part == end_part):
                    raise ValueError(f"ambiguous verse range in {book} {chapter}")
                bridges.add((chapter, start, end, value))
            # An unsuffixed endpoint includes every part of that verse.
            # Keep parts until after overlap checks (1a, 1b-2a, 2b is valid).
            spans[chapter].append(((start, start_part), (end, end_part or "z")))
        else:
            raise ValueError("unknown structural marker")
    if book is None:
        raise ValueError("missing book ID")
    chapters = {}
    for number, intervals in spans.items():
        covered = set()
        previous = None
        for left, right in sorted(intervals):
            if previous is not None and left <= previous:
                raise ValueError(f"duplicate or overlapping verse markers in {book} {number}")
            covered.update(range(left[0], right[0] + 1))
            previous = right
        chapters[number] = covered
    return book, chapters, bridges


def validate_structure(structure: dict) -> None:
    """Check local summary JSON against the extractor's marker and bounds rules."""
    if not isinstance(structure, dict) or structure.keys() - {"maxVerses", "skippedVerses", "bridges"}:
        raise ValueError("Expected only maxVerses, skippedVerses and bridges")
    maxima = structure.get("maxVerses")
    if not isinstance(maxima, dict) or not maxima:
        raise ValueError("Expected a nonempty maxVerses object")
    for book, counts in maxima.items():
        if (not isinstance(book, str) or not re.fullmatch(r"[A-Z0-9]{3}", book)
                or not isinstance(counts, list) or not 1 <= len(counts) <= 9999
                or any(type(n) is not int or not 0 <= n <= 9999 for n in counts)):
            raise ValueError("Invalid book code or chapter counts in maxVerses")

    # Replay the same marker parser so a subverse bridge cannot silently be
    # rounded to its whole-verse endpoints or intersect a reported gap.
    grouped = {}
    for field in ("skippedVerses", "bridges"):
        refs = structure.get(field, [])
        if not isinstance(refs, list):
            raise ValueError(f"{field} must be an array")
        for index, ref in enumerate(refs):
            where = f"{field}[{index}]"
            if not isinstance(ref, str):
                raise ValueError(f"Invalid reference in {where}")
            book, _, tail = ref.partition(" ")
            chapter, _, label = tail.partition(":")
            match = VERSE.fullmatch(label)
            if book not in maxima or not CHAPTER.fullmatch(chapter) or not match:
                raise ValueError(f"Invalid reference in {where}")
            ch = int(chapter)
            limit = maxima[book][ch - 1] if ch <= len(maxima[book]) else 0
            start, part, end, _ = match.groups()
            if field == "skippedVerses":
                if part or end or not 0 < int(start) < limit:
                    raise ValueError(f"Expected an interior numeric gap in {where}")
            elif not end or not limit or int(end) > limit:
                raise ValueError(f"Expected an in-bounds bridge in {where}")
            grouped.setdefault((book, chapter), []).append(("v", label))
    for (book, chapter), markers in grouped.items():
        read_book([("id", book), ("c", chapter), *markers])


def extract_structure(directory: Path) -> dict:
    if not directory.is_dir():
        raise ValueError("expected an edition directory")
    maxima = {}
    gaps = []
    bridges = []
    seen_books = {}
    for path in sorted(directory.rglob("*")):
        suffix = path.suffix.lower()
        if suffix not in {".usfm", ".sfm", ".usx"} or not path.is_file():
            continue
        markers = usx_markers(path) if suffix == ".usx" else usfm_markers(path)
        try:
            book, chapters, ranges = read_book(markers)
        except ET.ParseError as exc:
            line, column = exc.position
            raise ValueError(f"{path}: malformed USX at line {line}, column {column}") from exc
        except (LookupError, UnicodeError) as exc:
            raise ValueError(f"{path}: invalid or unsupported text encoding") from exc
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if book in seen_books:
            raise ValueError(f"{path}: duplicate book {book} (also in {seen_books[book]})")
        seen_books[book] = path
        if not chapters:  # Front matter and other unnumbered peripheral books.
            continue
        counts = [0] * max(chapters)
        for chapter, verses in chapters.items():
            counts[chapter - 1] = max(verses, default=0)
            gaps.extend((book, chapter, v) for v in range(1, counts[chapter - 1]) if v not in verses)
        maxima[book] = counts
        bridges.extend((book, *span) for span in ranges)
    if not maxima:
        raise ValueError("no numbered chapters found in .usfm, .sfm or .usx files")
    return {
        "maxVerses": dict(sorted(maxima.items())),
        "skippedVerses": [f"{b} {ch}:{v}" for b, ch, v in sorted(gaps)],
        "bridges": [f"{b} {ch}:{label}" for b, ch, _, _, label in sorted(bridges)],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="local edition directory")
    args = parser.parse_args()
    try:
        structure = extract_structure(args.directory)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")
    json.dump(structure, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    main()
