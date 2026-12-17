"""Multi-hop Bible versification resolver."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Any

from .model import (
    NT_27_BOOKS,
    PROTESTANT_66_BOOKS,
    FallbackAnchor,
    Hop,
    MappingRule,
    Omission,
    ResolutionResult,
    Scheme,
    TranslationProfile,
    UnmappedRule,
    VersePoint,
    VerseSpan,
)
from .ref import coalesce_points, expand_span_points, parse_span

EdgeEntry = tuple[tuple[VersePoint, ...], str, str | None]


def _whole_renumber(point: VersePoint, direct: dict[VersePoint, EdgeEntry],
                    reverse: dict[VersePoint, EdgeEntry]) -> EdgeEntry | None:
    entry = direct.get(point)
    if not entry:
        return None
    targets, kind, _ = entry
    if kind not in ("renumber", "renumbered") or len(targets) != 1 or targets[0].part:
        return None
    back = reverse.get(targets[0])
    return entry if back and back[0] == (point,) and back[1] in ("renumber", "renumbered") else None


def _point_entry(point: VersePoint, direct: dict[VersePoint, EdgeEntry],
                 reverse: dict[VersePoint, EdgeEntry]) -> EdgeEntry | None:
    entry = direct.get(point)
    if entry or not point.part:
        return entry
    whole = _whole_renumber(replace(point, part=None), direct, reverse)
    if whole:
        return ((replace(whole[0][0], part=point.part),), "partial", whole[2])
    return None


def _default_repo_root() -> Path:
    # packages/python/linkaverse/resolver.py -> repo root is 3 parents up
    return Path(__file__).resolve().parents[3]


def _prefer_youversion_candidate(existing: str | None, candidate: str) -> bool:
    if existing is None:
        return True
    cand_yvp = candidate.startswith("yvp-")
    exist_yvp = existing.startswith("yvp-")
    if cand_yvp != exist_yvp:
        return cand_yvp
    return candidate < existing


class _UnmappedSet:
    """Fast book / chapter / point matcher for explicit honest abstentions."""

    def __init__(self) -> None:
        self.books: dict[str, str | None] = {}
        self.chapters: dict[tuple[str, int], str | None] = {}
        self.points: dict[VersePoint, str | None] = {}

    def add(self, ref: str, note: str | None, max_verses: dict[str, list[int]]) -> None:
        raw = ref.strip()
        if " " not in raw:
            self.books.setdefault(raw, note)
            return
        book, rest = raw.split(" ", 1)
        if ":" not in rest:
            self.chapters.setdefault((book, int(rest)), note)
            return
        try:
            pts = expand_span_points(parse_span(raw), max_verses)
        except ValueError:
            return
        for pt in pts:
            self.points.setdefault(pt, note)

    def match(self, pt: VersePoint) -> tuple[bool, str | None]:
        if pt in self.points:
            return True, self.points[pt]
        if pt.part is not None:
            whole = replace(pt, part=None)
            if whole in self.points:
                return True, self.points[whole]
        ch_key = (pt.book, pt.chapter)
        if ch_key in self.chapters:
            return True, self.chapters[ch_key]
        if pt.book in self.books:
            return True, self.books[pt.book]
        return False, None


class _NodeIndex:
    """Directional mapping index for one scheme or translation profile to its parent."""

    def __init__(
        self,
        node_id: str,
        parent_id: str | None,
        max_verses: dict[str, list[int]],
        rules: tuple[MappingRule, ...],
        profile: TranslationProfile | None = None,
        parent_max_verses: dict[str, list[int]] | None = None,
        excluded_verses: tuple[VerseSpan, ...] = (),
        absent_in_parent: tuple[VerseSpan, ...] = (),
        omitted_parent_verses: tuple[VerseSpan, ...] = (),
        unmapped: tuple[UnmappedRule, ...] = (),
    ) -> None:
        self.node_id = node_id
        self.parent_id = parent_id
        self.max_verses = max_verses
        self.parent_max_verses = parent_max_verses or max_verses
        self.profile = profile
        self.forward: dict[VersePoint, EdgeEntry] = {}
        self.inverse: dict[VersePoint, EdgeEntry] = {}
        self.forward_parts: dict[tuple[str, int, int], list[EdgeEntry]] = defaultdict(list)
        self.inverse_parts: dict[tuple[str, int, int], list[EdgeEntry]] = defaultdict(list)
        self.excluded: set[VersePoint] = set()
        self.absent_in_parent: set[VersePoint] = set()
        self.omitted_parent: set[VersePoint] = set()
        self.unmapped_source = _UnmappedSet()
        self.unmapped_parent = _UnmappedSet()

        for rule in rules:
            self._index_rule(rule)
        for span in excluded_verses:
            self.excluded.update(expand_span_points(span, self.max_verses))
        for span in absent_in_parent:
            self.absent_in_parent.update(expand_span_points(span, self.max_verses))
        for span in omitted_parent_verses:
            self.omitted_parent.update(expand_span_points(span, self.parent_max_verses))
        for item in unmapped:
            if item.side in ("both", "source"):
                self.unmapped_source.add(item.ref, item.note, self.max_verses)
            if item.side in ("both", "parent"):
                self.unmapped_parent.add(item.ref, item.note, self.parent_max_verses)

    def in_bounds(self, pt: VersePoint) -> bool:
        chapters = self.max_verses.get(pt.book)
        if not chapters or pt.chapter < 1 or pt.chapter > len(chapters):
            return False
        max_v = chapters[pt.chapter - 1]
        return max_v > 0 and pt.verse <= max_v

    @staticmethod
    def _in_set(pt: VersePoint, points: set[VersePoint]) -> bool:
        if not points:
            return False
        if pt in points:
            return True
        return pt.part is not None and replace(pt, part=None) in points

    def is_excluded(self, pt: VersePoint) -> bool:
        return self._in_set(pt, self.excluded)

    def is_absent_in_parent(self, pt: VersePoint) -> bool:
        return self._in_set(pt, self.absent_in_parent)

    def is_omitted_parent(self, pt: VersePoint) -> bool:
        return self._in_set(pt, self.omitted_parent)

    def _index_rule(self, rule: MappingRule) -> None:
        try:
            src_pts = expand_span_points(rule.source, self.max_verses)
            dst_pts = expand_span_points(rule.target, self.parent_max_verses)
        except ValueError:
            # Skip cross-chapter spans missing maxVerses metadata during indexing
            return

        if len(src_pts) == len(dst_pts):
            for s, d in zip(src_pts, dst_pts):
                kind = rule.kind
                if kind in ("parallel_range", "cross_book"):
                    kind = "renumbered"
                if s not in self.forward:
                    self.forward[s] = ((d,), kind, rule.note)
                if d not in self.inverse:
                    self.inverse[d] = ((s,), kind, rule.note)
                if s.part is not None:
                    self.forward_parts[(s.book, s.chapter, s.verse)].append(
                        ((d,), "partial", rule.note)
                    )
                if d.part is not None:
                    self.inverse_parts[(d.book, d.chapter, d.verse)].append(
                        ((s,), "partial", rule.note)
                    )
        elif len(src_pts) == 1 and len(dst_pts) > 1:
            s = src_pts[0]
            self.forward[s] = (tuple(dst_pts), "split", rule.note)
            for d in dst_pts:
                if d not in self.inverse:
                    self.inverse[d] = ((s,), "merged", rule.note)
        elif len(src_pts) > 1 and len(dst_pts) == 1:
            d = dst_pts[0]
            for s in src_pts:
                if s not in self.forward:
                    self.forward[s] = ((d,), "merged", rule.note)
            self.inverse[d] = (tuple(src_pts), "split", rule.note)


class LinkaverseEngine:
    """In-memory multi-hop resolver across compiled schemes and translation profiles."""

    def __init__(
        self,
        schemes: dict[str, Scheme],
        profiles: dict[str, TranslationProfile],
    ) -> None:
        self.schemes = schemes
        self.profiles = profiles
        self._nodes: dict[str, _NodeIndex] = {}

        for sid, scheme in schemes.items():
            parent_mv = (
                schemes[scheme.based_on].max_verses
                if scheme.based_on and scheme.based_on in schemes
                else scheme.max_verses
            )
            self._nodes[sid] = _NodeIndex(
                node_id=sid,
                parent_id=scheme.based_on,
                max_verses=scheme.max_verses,
                rules=scheme.mappings,
                parent_max_verses=parent_mv,
                excluded_verses=scheme.excluded_verses,
                absent_in_parent=scheme.absent_in_parent,
                omitted_parent_verses=scheme.omitted_parent_verses,
                unmapped=scheme.unmapped,
            )

        for pid, profile in profiles.items():
            if profile.base_scheme not in schemes:
                raise ValueError(
                    f"Profile {pid!r} references unknown baseScheme {profile.base_scheme!r}"
                )
            base = schemes[profile.base_scheme]
            merged_max = {b: list(chaps) for b, chaps in base.max_verses.items()}
            for book, overrides in profile.max_verse_overrides.items():
                chapters = merged_max.setdefault(book, [])
                for ch, mv in overrides.items():
                    if ch < 1:
                        continue
                    if ch > len(chapters):
                        chapters.extend([0] * (ch - len(chapters)))
                    chapters[ch - 1] = mv
            self._nodes[pid] = _NodeIndex(
                node_id=pid,
                parent_id=profile.base_scheme,
                max_verses=merged_max,
                rules=profile.mapping_overrides,
                profile=profile,
                parent_max_verses=base.max_verses,
                unmapped=profile.unmapped,
            )

        self._youversion_index: dict[int, str] = {}
        for pid, profile in profiles.items():
            bid = profile.youversion_id
            if isinstance(bid, int) and not isinstance(bid, bool) and bid > 0:
                if _prefer_youversion_candidate(self._youversion_index.get(bid), pid):
                    self._youversion_index[bid] = pid

    @classmethod
    def from_directories(
        cls,
        schemes_dir: Path | None = None,
        profiles_dir: Path | None = None,
    ) -> LinkaverseEngine:
        root = _default_repo_root()
        s_dir = schemes_dir or (root / "data/compiled/schemes")
        p_dir = profiles_dir or (root / "registry/profiles")

        schemes: dict[str, Scheme] = {}
        for path in sorted(s_dir.glob("*.json")):
            raw = json.loads(path.read_text(encoding="utf-8"))
            rules: list[MappingRule] = []
            for r in raw.get("mappings", []):
                try:
                    src = parse_span(r["source"])
                    dst = parse_span(r["target"])
                except ValueError:
                    # Skip known upstream malformed entries until patched
                    continue
                rules.append(
                    MappingRule(
                        source=src,
                        target=dst,
                        kind=r["kind"],
                        note=r.get("note"),
                        provenance=r.get("provenance"),
                    )
                )
            schemes[raw["id"]] = Scheme(
                id=raw["id"],
                name=raw["name"],
                based_on=raw.get("basedOn"),
                max_verses=raw["maxVerses"],
                mappings=tuple(rules),
                excluded_verses=tuple(parse_span(s) for s in raw.get("excludedVerses", [])),
                absent_in_parent=tuple(parse_span(s) for s in raw.get("absentInParent", [])),
                omitted_parent_verses=tuple(parse_span(s) for s in raw.get("omittedParentVerses", [])),
                unmapped=tuple(
                    UnmappedRule(
                        ref=u["ref"],
                        side=u.get("side", "both"),
                        reason=u.get("reason", "unverified_structural_delta"),
                        note=u.get("note"),
                    )
                    for u in raw.get("unmapped", [])
                ),
            )

        profiles: dict[str, TranslationProfile] = {}
        if p_dir.exists():
            for path in sorted(p_dir.glob("*.json")):
                raw = json.loads(path.read_text(encoding="utf-8"))
                canon_obj = raw["canon"]
                canon_type = canon_obj["type"]
                canon_books: frozenset[str] | None = None
                if "books" in canon_obj:
                    canon_books = frozenset(canon_obj["books"])
                elif canon_type == "protestant_66":
                    canon_books = PROTESTANT_66_BOOKS
                elif canon_type == "nt_only":
                    canon_books = NT_27_BOOKS

                omissions = {
                    o["ref"]: Omission(
                        ref=o["ref"],
                        reason=o["reason"],
                        in_footnote=bool(o.get("inFootnote", False)),
                        fallback_anchor=o.get("fallbackAnchor"),
                        note=o.get("note"),
                    )
                    for o in raw.get("omissions", [])
                }
                bridges = tuple(parse_span(b) for b in raw.get("bridges", []))
                overrides = tuple(
                    MappingRule(
                        source=parse_span(r["source"]),
                        target=parse_span(r["target"]),
                        kind=r["kind"],
                        note=r.get("note"),
                    )
                    for r in raw.get("mappingOverrides", [])
                )
                mv_overrides = {
                    book: {int(ch): int(v) for ch, v in ch_map.items()}
                    for book, ch_map in raw.get("maxVerseOverrides", {}).items()
                }
                unmapped = tuple(
                    UnmappedRule(
                        ref=u["ref"],
                        side=u.get("side", "both"),
                        reason=u.get("reason", "unverified_structural_delta"),
                        note=u.get("note"),
                    )
                    for u in raw.get("unmapped", [])
                )
                ext = raw.get("externalIds")
                raw_yvp = ext.get("youversion") if isinstance(ext, dict) else None
                youversion_id = (
                    raw_yvp
                    if isinstance(raw_yvp, int) and not isinstance(raw_yvp, bool) and raw_yvp > 0
                    else None
                )
                profiles[raw["id"]] = TranslationProfile(
                    id=raw["id"],
                    abbreviation=raw["abbreviation"],
                    language=raw["language"],
                    base_scheme=raw["baseScheme"],
                    canon_type=canon_type,
                    canon_books=canon_books,
                    max_verse_overrides=mv_overrides,
                    omissions=omissions,
                    bridges=bridges,
                    mapping_overrides=overrides,
                    unmapped=unmapped,
                    youversion_id=youversion_id,
                )

        return cls(schemes=schemes, profiles=profiles)

    def available_ids(self) -> list[str]:
        return sorted(self._nodes.keys())

    def profile_id_for_youversion(self, bible_id: int) -> str | None:
        if isinstance(bible_id, bool) or not isinstance(bible_id, int) or bible_id <= 0:
            return None
        return self._youversion_index.get(bible_id)

    def resolve_youversion(
        self, source_ref: str, source_bible_id: int, target_bible_id: int
    ) -> ResolutionResult:
        source_id = self.profile_id_for_youversion(source_bible_id)
        if source_id is None:
            raise KeyError(f"Unknown YouVersion Bible ID: {source_bible_id!r}")
        target_id = self.profile_id_for_youversion(target_bible_id)
        if target_id is None:
            raise KeyError(f"Unknown YouVersion Bible ID: {target_bible_id!r}")
        return self.resolve(source_ref, source_id, target_id)

    def _ancestors(self, node_id: str) -> list[str]:
        chain: list[str] = []
        seen: set[str] = set()
        cur: str | None = node_id
        while cur is not None:
            if cur in seen:
                raise ValueError(f"Cycle detected in scheme hierarchy at {cur!r}")
            if cur not in self._nodes:
                raise KeyError(f"Unknown scheme or profile: {cur!r}")
            seen.add(cur)
            chain.append(cur)
            cur = self._nodes[cur].parent_id
        return chain

    def _path(self, source_id: str, target_id: str) -> tuple[list[str], list[str], str]:
        src_chain = self._ancestors(source_id)
        dst_chain = self._ancestors(target_id)
        dst_set = set(dst_chain)
        lca: str | None = None
        for node in src_chain:
            if node in dst_set:
                lca = node
                break
        if lca is None:
            raise ValueError(f"No shared ancestor between {source_id!r} and {target_id!r}")
        up = src_chain[: src_chain.index(lca)]
        down = list(reversed(dst_chain[: dst_chain.index(lca)]))
        return up, down, lca

    def _book_in_node(self, node_id: str, book: str) -> bool:
        node = self._nodes[node_id]
        if node.profile is not None and node.profile.canon_books is not None:
            return book in node.profile.canon_books
        return book in node.max_verses

    def resolve(self, source_ref: str, source_id: str, target_id: str) -> ResolutionResult:
        if source_id not in self._nodes:
            raise KeyError(f"Unknown source scheme/profile: {source_id!r}")
        if target_id not in self._nodes:
            raise KeyError(f"Unknown target scheme/profile: {target_id!r}")

        src_span = parse_span(source_ref)
        norm_src = src_span.format()
        src_node = self._nodes[source_id]
        # Expansion can silently skip a missing chapter or an invalid start.
        # Validate the complete source before taking even the identity path.
        if (not self._book_in_node(source_id, src_span.book)
                or not src_node.in_bounds(src_span.start_point)
                or not src_node.in_bounds(src_span.end_point)
                or any(src_node.max_verses[src_span.book][ch - 1] <= 0
                       for ch in range(src_span.start_chapter + 1, src_span.end_chapter))):
            return ResolutionResult(source=source_id, source_ref=norm_src, target=target_id,
                                    status="unmapped", targets=())

        if source_id == target_id:
            return ResolutionResult(
                source=source_id,
                source_ref=norm_src,
                target=target_id,
                status="exact",
                targets=(src_span,),
            )

        points = expand_span_points(src_span, src_node.max_verses)
        up, down, _lca = self._path(source_id, target_id)
        # Same-verse section labels may skip letters (e.g. Greek Esther skips j).
        # Expand from the first applicable mapping edge rather than guessing a sequence.
        if (src_span.start_chapter == src_span.end_chapter and src_span.start_verse == src_span.end_verse
                and src_span.start_part and src_span.end_part and src_span.start_part != src_span.end_part):
            edges = [(self._nodes[n].forward, self._nodes[n].inverse) for n in up]
            edges.extend((self._nodes[n].inverse, self._nodes[n].forward) for n in down)
            whole = replace(src_span.start_point, part=None)
            points = []
            for direct, reverse in edges:
                labels = sorted(p.part for p in direct if p.part and p.book == whole.book
                                and p.chapter == whole.chapter and p.verse == whole.verse)
                if labels:
                    points = [replace(src_span.start_point, part=label) for label in labels
                              if src_span.start_part <= label <= src_span.end_part]
                    break
                if whole in direct:
                    mapping = _whole_renumber(whole, direct, reverse)
                    if not mapping:
                        break
                    whole = mapping[0][0]
            if not points or points[0] != src_span.start_point or points[-1] != src_span.end_point:
                return ResolutionResult(source=source_id, source_ref=norm_src, target=target_id,
                                        status="unmapped", targets=())
        current_points = list(points)
        hops: list[Hop] = []
        notes: list[str] = []
        observed_kinds: set[str] = set()
        dropped_absent = False
        unmapped_books: list[str] = []

        if src_node.excluded:
            filtered = [pt for pt in current_points if not src_node.is_excluded(pt)]
            if len(filtered) != len(current_points):
                observed_kinds.add("partial")
            current_points = filtered

        # Upward hops: node -> node.parent
        for node_id in up:
            node = self._nodes[node_id]
            next_points: list[VersePoint] = []
            for pt in current_points:
                entry = _point_entry(pt, node.forward, node.inverse)
                if entry:
                    mapped, kind, note = entry
                    next_points.extend(mapped)
                    observed_kinds.add(kind)
                    if note:
                        notes.append(note)
                elif pt.part is None and (pt.book, pt.chapter, pt.verse) in node.forward_parts:
                    for mapped, kind, note in node.forward_parts[(pt.book, pt.chapter, pt.verse)]:
                        next_points.extend(mapped)
                        observed_kinds.add(kind)
                        if note:
                            notes.append(note)
                elif node.is_excluded(pt):
                    observed_kinds.add("partial")
                elif node.is_absent_in_parent(pt):
                    observed_kinds.add("partial")
                    dropped_absent = True
                else:
                    is_unmapped, u_note = node.unmapped_source.match(pt)
                    if is_unmapped:
                        observed_kinds.add("partial")
                        unmapped_books.append(pt.book)
                        if u_note:
                            notes.append(u_note)
                    else:
                        next_points.append(pt)
            current_points = next_points
            if node.parent_id is not None:
                hop_spans = coalesce_points(current_points)
                hops.append(
                    Hop(
                        from_id=node_id,
                        to_id=node.parent_id,
                        ref=", ".join(s.format() for s in hop_spans),
                    )
                )

        # Downward hops: parent -> child
        for node_id in down:
            node = self._nodes[node_id]
            next_points = []
            for pt in current_points:
                entry = _point_entry(pt, node.inverse, node.forward)
                if entry:
                    mapped, kind, note = entry
                    next_points.extend(mapped)
                    observed_kinds.add(kind)
                    if note:
                        notes.append(note)
                elif pt.part is None and (pt.book, pt.chapter, pt.verse) in node.inverse_parts:
                    for mapped, kind, note in node.inverse_parts[(pt.book, pt.chapter, pt.verse)]:
                        next_points.extend(mapped)
                        observed_kinds.add(kind)
                        if note:
                            notes.append(note)
                elif node.is_omitted_parent(pt) or node.is_excluded(pt):
                    observed_kinds.add("partial")
                    dropped_absent = True
                else:
                    is_unmapped, u_note = node.unmapped_parent.match(pt)
                    if is_unmapped:
                        observed_kinds.add("partial")
                        unmapped_books.append(pt.book)
                        if u_note:
                            notes.append(u_note)
                    else:
                        next_points.append(pt)
            current_points = next_points
            if node.parent_id is not None:
                hop_spans = coalesce_points(current_points)
                hops.append(
                    Hop(
                        from_id=node.parent_id,
                        to_id=node_id,
                        ref=", ".join(s.format() for s in hop_spans),
                    )
                )

        target_node = self._nodes[target_id]
        if target_node.excluded:
            filtered = [pt for pt in current_points if not target_node.is_excluded(pt)]
            if len(filtered) != len(current_points):
                observed_kinds.add("partial")
                dropped_absent = True
            current_points = filtered

        if not current_points:
            if not dropped_absent and unmapped_books and all(
                not self._book_in_node(target_id, b) for b in unmapped_books
            ):
                return ResolutionResult(
                    source=source_id,
                    source_ref=norm_src,
                    target=target_id,
                    status="absent_canon",
                    targets=(),
                    hops=tuple(hops),
                    note=f"Book {unmapped_books[0]} is not present in {target_id}.",
                )
            return ResolutionResult(
                source=source_id,
                source_ref=norm_src,
                target=target_id,
                status="absent_textual_variant" if (dropped_absent and not unmapped_books) else "unmapped",
                targets=(),
                hops=tuple(hops),
                note=notes[0] if notes else None,
            )

        # Check target canon presence
        if all(not self._book_in_node(target_id, pt.book) for pt in current_points):
            return ResolutionResult(
                source=source_id,
                source_ref=norm_src,
                target=target_id,
                status="absent_canon",
                targets=(),
                fallback=None,
                hops=tuple(hops),
                note=f"Book {current_points[0].book} is not present in {target_id}.",
            )
        present_points = [pt for pt in current_points if self._book_in_node(target_id, pt.book)]
        if len(present_points) != len(current_points):
            current_points = present_points
            observed_kinds.add("partial")

        # Check target profile omissions
        target_node = self._nodes[target_id]
        bridges = target_node.profile.bridges if target_node.profile is not None else ()
        if target_node.profile is not None:
            prof = target_node.profile
            # Omissions
            omitted_matches = [
                prof.omissions[pt.format()]
                for pt in current_points
                if pt.format() in prof.omissions
            ]
            if omitted_matches and len(omitted_matches) == len(current_points):
                om = omitted_matches[0]
                fallback = (
                    FallbackAnchor(
                        ref=om.fallback_anchor,
                        kind="surrounding_context",
                        in_footnote=om.in_footnote,
                    )
                    if om.fallback_anchor
                    else None
                )
                status = {
                    "editorial": "unmapped",
                    "textual_variant": "absent_textual_variant",
                }.get(om.reason, "absent_canon")
                return ResolutionResult(
                    source=source_id,
                    source_ref=norm_src,
                    target=target_id,
                    status=status,
                    targets=(),
                    fallback=fallback,
                    hops=tuple(hops),
                    note=om.note,
                )
            if omitted_matches:
                omitted_refs = {om.ref for om in omitted_matches}
                current_points = [pt for pt in current_points if pt.format() not in omitted_refs]
                observed_kinds.add("partial")
                if omitted_matches[0].note:
                    notes.append(omitted_matches[0].note)

        # Check verse bridges alongside target chapter bounds integrity
        if bridges:
            bridged_spans: list[VerseSpan] = []
            plain: list[VersePoint] = []
            seen_bridges: set[VerseSpan] = set()
            for pt in current_points:
                matched_bridge = None
                for br in bridges:
                    if (
                        br.book == pt.book
                        and br.start_chapter == pt.chapter == br.end_chapter
                        and br.start_verse <= pt.verse <= br.end_verse
                    ):
                        matched_bridge = br
                        break
                if matched_bridge is not None:
                    if matched_bridge not in seen_bridges:
                        bridged_spans.extend(coalesce_points(plain))
                        plain.clear()
                        seen_bridges.add(matched_bridge)
                        bridged_spans.append(matched_bridge)
                elif target_node.in_bounds(pt):
                    plain.append(pt)
                else:
                    observed_kinds.add("partial")
            if seen_bridges:
                bridged_spans.extend(coalesce_points(plain))
                return ResolutionResult(
                    source=source_id,
                    source_ref=norm_src,
                    target=target_id,
                    status="partial" if "partial" in observed_kinds else "merged",
                    targets=tuple(bridged_spans),
                    hops=tuple(hops),
                    note=notes[0] if notes else None,
                )
            current_points = plain
        else:
            in_bounds_pts = [pt for pt in current_points if target_node.in_bounds(pt)]
            if len(in_bounds_pts) != len(current_points):
                observed_kinds.add("partial")
            current_points = in_bounds_pts

        target_spans = coalesce_points(current_points)
        if not target_spans:
            return ResolutionResult(
                source=source_id,
                source_ref=norm_src,
                target=target_id,
                status="unmapped",
                targets=(),
                hops=tuple(hops),
                note=notes[0] if notes else None,
            )

        # Deduplicated point counts determine split/merged cleanly
        unique_target_pts: list[VersePoint] = []
        seen_t: set[VersePoint] = set()
        for pt in current_points:
            if pt not in seen_t:
                seen_t.add(pt)
                unique_target_pts.append(pt)

        if "partial" in observed_kinds or any(
            s.start_part is not None or s.end_part is not None for s in target_spans
        ):
            status = "partial"
        elif len(points) == 1 and len(unique_target_pts) > 1:
            status = "split"
        elif len(points) > 1 and len(unique_target_pts) < len(points):
            status = "merged"
        elif "split" in observed_kinds:
            status = "split"
        elif "merged" in observed_kinds:
            status = "merged"
        elif target_spans == (src_span,):
            status = "exact"
        else:
            status = "renumbered"

        return ResolutionResult(
            source=source_id,
            source_ref=norm_src,
            target=target_id,
            status=status,
            targets=target_spans,
            hops=tuple(hops),
            note=notes[0] if notes else None,
        )
