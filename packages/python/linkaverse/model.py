"""Typed data structures for Linkaverse schemes, profiles, and resolutions."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


PROTESTANT_66_BOOKS: frozenset[str] = frozenset(
    {
        "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT", "1SA", "2SA",
        "1KI", "2KI", "1CH", "2CH", "EZR", "NEH", "EST", "JOB", "PSA", "PRO",
        "ECC", "SNG", "ISA", "JER", "LAM", "EZK", "DAN", "HOS", "JOL", "AMO",
        "OBA", "JON", "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL",
        "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
        "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
        "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
    }
)


NT_27_BOOKS: frozenset[str] = frozenset({
    "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH", "PHP", "COL",
    "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS", "1PE", "2PE", "1JN", "2JN",
    "3JN", "JUD", "REV",
})


@dataclass(frozen=True, order=True)
class VersePoint:
    book: str
    chapter: int
    verse: int
    part: str | None = None

    def format(self) -> str:
        suffix = self.part or ""
        return f"{self.book} {self.chapter}:{self.verse}{suffix}"


@dataclass(frozen=True)
class VerseSpan:
    book: str
    start_chapter: int
    start_verse: int
    end_chapter: int
    end_verse: int
    start_part: str | None = None
    end_part: str | None = None

    @property
    def is_single_verse(self) -> bool:
        return (
            self.start_chapter == self.end_chapter
            and self.start_verse == self.end_verse
            and self.start_part == self.end_part
        )

    @property
    def start_point(self) -> VersePoint:
        return VersePoint(self.book, self.start_chapter, self.start_verse, self.start_part)

    @property
    def end_point(self) -> VersePoint:
        return VersePoint(self.book, self.end_chapter, self.end_verse, self.end_part)

    def format(self) -> str:
        sp = self.start_part or ""
        ep = self.end_part or ""
        if self.is_single_verse:
            return f"{self.book} {self.start_chapter}:{self.start_verse}{sp}"
        if self.start_chapter == self.end_chapter:
            return f"{self.book} {self.start_chapter}:{self.start_verse}{sp}-{self.end_verse}{ep}"
        return (
            f"{self.book} {self.start_chapter}:{self.start_verse}{sp}-"
            f"{self.end_chapter}:{self.end_verse}{ep}"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "ref": self.format(),
            "book": self.book,
            "startChapter": self.start_chapter,
            "startVerse": self.start_verse,
            "startPart": self.start_part,
            "endChapter": self.end_chapter,
            "endVerse": self.end_verse,
            "endPart": self.end_part,
        }


@dataclass(frozen=True)
class MappingRule:
    source: VerseSpan
    target: VerseSpan
    kind: str
    note: str | None = None
    provenance: str | None = None


@dataclass(frozen=True)
class Omission:
    ref: str
    reason: str
    in_footnote: bool = False
    fallback_anchor: str | None = None
    note: str | None = None


@dataclass(frozen=True)
class UnmappedRule:
    ref: str
    side: str = "both"
    reason: str = "unverified_structural_delta"
    note: str | None = None


@dataclass(frozen=True)
class Scheme:
    id: str
    name: str
    based_on: str | None
    max_verses: dict[str, list[int]]
    mappings: tuple[MappingRule, ...]
    excluded_verses: tuple[VerseSpan, ...] = ()
    absent_in_parent: tuple[VerseSpan, ...] = ()
    omitted_parent_verses: tuple[VerseSpan, ...] = ()
    unmapped: tuple[UnmappedRule, ...] = ()


@dataclass(frozen=True)
class TranslationProfile:
    id: str
    abbreviation: str
    language: str
    base_scheme: str
    canon_type: str
    canon_books: frozenset[str] | None
    max_verse_overrides: dict[str, dict[int, int]]
    omissions: dict[str, Omission]
    bridges: tuple[VerseSpan, ...]
    mapping_overrides: tuple[MappingRule, ...]
    unmapped: tuple[UnmappedRule, ...] = ()
    youversion_id: int | None = None


@dataclass(frozen=True)
class FallbackAnchor:
    ref: str
    kind: str
    in_footnote: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "ref": self.ref,
            "kind": self.kind,
            "inFootnote": self.in_footnote,
        }


@dataclass(frozen=True)
class Hop:
    from_id: str
    to_id: str
    ref: str

    def to_dict(self) -> dict[str, Any]:
        return {"from": self.from_id, "to": self.to_id, "ref": self.ref}


@dataclass(frozen=True)
class ResolutionResult:
    source: str
    source_ref: str
    target: str
    status: str
    targets: tuple[VerseSpan, ...]
    fallback: FallbackAnchor | None = None
    hops: tuple[Hop, ...] = field(default_factory=tuple)
    note: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "source": self.source,
            "sourceRef": self.source_ref,
            "target": self.target,
            "status": self.status,
            "targets": [t.to_dict() for t in self.targets],
        }
        if self.fallback is not None:
            out["fallback"] = self.fallback.to_dict()
        if self.hops:
            out["hops"] = [h.to_dict() for h in self.hops]
        if self.note:
            out["note"] = self.note
        return out
