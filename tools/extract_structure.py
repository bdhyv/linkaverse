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


MARKER = re.compile(r"\\(id|c|v)(?=\s|$)[ \t]*([^\s\\]*)")
VERSE = re.compile(r"([0-9]+)([a-z]*)(?:-([0-9]+)([a-z]*))?")


def usfm_markers(path: Path) -> Iterator[tuple[str, str]]:
    with path.open(encoding="utf-8-sig") as source:
        for line in source:
            # A translator's remark may quote marker syntax as prose.
            line = re.split(r"\\rem(?=\s|$)", line, maxsplit=1)[0]
            yield from (match.groups() for match in MARKER.finditer(line))


def usx_markers(path: Path) -> Iterator[tuple[str, str]]:
    fields = {"book": ("id", "code"), "chapter": ("c", "number"), "verse": ("v", "number")}
    for event, element in ET.iterparse(path, events=("start", "end")):
        if event == "end":
            element.clear()
            continue
        tag = element.tag.rsplit("}", 1)[-1]
        if tag in fields and "eid" not in element.attrib:
            marker, attribute = fields[tag]
            yield marker, element.get(attribute, "")


def read_book(markers: Iterable[tuple[str, str]]):
    book = None
    chapter = None
    chapters = {}
    bridges = set()
    for marker, value in markers:
        if marker == "id":
            if book is not None or not re.fullmatch(r"[A-Z0-9]{3}", value):
                raise ValueError("expected one three-character book ID per file")
            book = value
        elif marker == "c":
            if book is None or not re.fullmatch(r"[0-9]+", value) or int(value) < 1:
                raise ValueError("expected a positive chapter number after the book ID")
            chapter = int(value)
            if chapter in chapters:
                raise ValueError(f"repeated chapter {book} {chapter}")
            chapters[chapter] = set()
        else:
            if chapter is None:
                raise ValueError("verse before chapter")
            match = VERSE.fullmatch(value)
            if not match:
                raise ValueError(f"unsupported verse number in {book} {chapter}")
            first, start_part, last, end_part = match.groups()
            start, end = int(first), int(last or first)
            if end < start or (last and end == start and start_part > end_part):
                raise ValueError(f"reversed verse range in {book} {chapter}")
            chapters[chapter].update(range(start, end + 1))
            if last is not None:
                bridges.add((chapter, start, end, value))
    if book is None:
        raise ValueError("missing book ID")
    return book, chapters, bridges


def extract_structure(directory: Path) -> dict:
    if not directory.is_dir():
        raise ValueError("expected an edition directory")
    maxima = {}
    gaps = []
    bridges = []
    seen_books = set()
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
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if book in seen_books:
            raise ValueError(f"{path}: duplicate book {book}; supply one edition")
        seen_books.add(book)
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
