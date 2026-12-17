#!/usr/bin/env python3
"""Compare base-only and edition-aware resolution at recorded YVP structural differences."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages/python"))
from linkaverse import LinkaverseEngine
from linkaverse.model import VersePoint, VerseSpan
from linkaverse.ref import expand_span_points, parse_span


def maximum(table, book, chapter):
    chapters = table.get(book, ())
    return chapters[chapter - 1] if 1 <= chapter <= len(chapters) else 0


def probes(profile, base, edition):
    return edge_probes(profile.omissions, profile.bridges, profile.mapping_overrides,
                       profile.max_verse_overrides, base, edition)


def edge_probes(omissions, bridges, mappings, overrides, base, edition):
    """Return unique (direction, reference) inputs and their overlapping structural triggers."""
    entries = defaultdict(set)

    def add(direction, span, reason, counts):
        points = expand_span_points(span, counts)
        for pt in points:
            entries[direction, pt.format()].update(reason)
        entries[direction, span.format()].update(reason)
        # Include neighbors to exercise the first and last boundary of a rule or count delta.
        for pt in (points[0], points[-1]):
            book, ch, v = pt.book, pt.chapter, pt.verse
            last = maximum(counts, book, ch)
            if last < v:
                continue
            start = VersePoint(book, ch, max(1, v - 1)) if v > 0 else pt
            end = VersePoint(book, ch, min(last, v + 1))
            if v == 1 and maximum(counts, book, ch - 1):
                start = VersePoint(book, ch - 1, maximum(counts, book, ch - 1))
            if v == last and maximum(counts, book, ch + 1):
                end = VersePoint(book, ch + 1, 1)
            window = VerseSpan(book, start.chapter, start.verse, end.chapter, end.verse)
            entries[direction, window.format()].update(reason)

    for ref in omissions:
        add("toProfile", parse_span(ref), {"omission"}, base)
    for span in bridges:
        add("toProfile", span, {"bridge"}, base)
    for rule in mappings:
        triggers = {"mapping"}
        if rule.source.book == rule.target.book and (
            rule.source.start_chapter != rule.target.start_chapter or
            rule.source.end_chapter != rule.target.end_chapter
        ):
            triggers.add("chapterShiftMapping")
        add("fromProfile", rule.source, triggers, edition)
        add("toProfile", rule.target, triggers, base)
    for book, changes in overrides.items():
        for ch, observed in changes.items():
            old = maximum(base, book, ch)
            if old == observed:
                continue
            direction, counts = ("fromProfile", edition) if observed > old else ("toProfile", base)
            add(direction, VerseSpan(book, ch, min(observed, old) + 1, ch, max(observed, old)),
                {"chapterMaximum"}, counts)
    return entries


def outcome(result, table):
    # An identity range can be serialized as one span or as successive chapter spans.
    # Retain printed bridge boundaries and all other material status changes.
    if result.status in {"exact", "renumbered"}:
        points = tuple(p for s in result.targets for p in expand_span_points(s, table))
        return "present", points, result.fallback
    return result.status, result.targets, result.fallback


def benchmark(engine):
    counts = Counter()
    features = defaultdict(Counter)
    kinds = defaultdict(Counter)
    pending = defaultdict(Counter)
    examples = {}
    statuses = Counter()
    observed = Counter()
    for pid, profile in sorted(engine.profiles.items()):
        if not pid.startswith("yvp-"):
            continue
        counts["profiles"] += 1
        base_id = profile.base_scheme
        base = engine.schemes[base_id].max_verses
        edition = dict(base)
        for book, overrides in profile.max_verse_overrides.items():
            values = list(base.get(book, ()))
            values.extend([0] * max(0, max(overrides, default=0) - len(values)))
            for ch, value in overrides.items():
                values[ch - 1] = value
            edition[book] = values
        cases = probes(profile, base, edition)
        if cases:
            counts["profilesWithProbes"] += 1
        for (direction, ref), reasons in sorted(cases.items()):
            span = parse_span(ref)
            shape = "point" if span.is_single_verse else "range"
            src, dst, destination = (pid, base_id, base) if direction == "fromProfile" else (base_id, pid, edition)
            full = engine.resolve(ref, src, dst)
            # Missing source chapters now abstain even on the identity path.
            # Compare both results; two identical abstentions are not a change.
            missing_base = span.start_chapter != span.end_chapter and (
                span.end_chapter > len(base.get(span.book, ())) or
                any(maximum(base, span.book, ch) == 0 for ch in range(span.start_chapter, span.end_chapter + 1)))
            if missing_base:
                counts["baseRangeUnavailable"] += 1
            naive = engine.resolve(ref, base_id, base_id)
            changed = outcome(naive, base) != outcome(full, destination)
            if naive.status == full.status == "unmapped" and not changed:
                observed["matchingAbstentions"] += 1
            counts["probes"] += 1
            counts["changed"] += changed
            kinds[shape]["probes"] += 1
            kinds[shape]["changed"] += changed
            for reason in reasons:
                features[reason]["probes"] += 1
                features[reason]["changed"] += changed
            if direction == "toProfile" and shape == "point":
                if ref in profile.omissions and not full.targets:
                    observed["recordedOmissionsCaught"] += 1
                if "bridge" in reasons and any(target in profile.bridges for target in full.targets):
                    observed["pointsReturningPrintedBridge"] += 1
            if changed and "chapterShiftMapping" in reasons:
                observed["changedChapterShiftProbes"] += 1
            if changed:
                statuses[full.status] += 1
            # Rank still-unmapped single coordinates (honestly abstained or leaked out-of-bounds).
            leaked_oob = any(
                not engine._nodes[dst].in_bounds(point)
                for s in full.targets for point in (s.start_point, s.end_point)
            )
            if leaked_oob:
                observed["leakedOutOfBoundsPoints"] += 1
            if shape == "point" and "chapterMaximum" in reasons and (
                (full.status == "unmapped" and not full.targets) or leaked_oob
            ):
                key = (span.book, span.start_chapter, direction)
                pending[key][pid] += 1
                examples.setdefault(key, {"profile": pid, "ref": ref})
    ranked = [{"book": book, "chapter": ch, "direction": direction, "profiles": len(members),
               "outOfBoundsPoints": sum(members.values()), "example": examples[book, ch, direction]}
              for (book, ch, direction), members in pending.items()]
    ranked.sort(key=lambda r: (-r["outOfBoundsPoints"], -r["profiles"], r["book"], r["chapter"], r["direction"]))
    return {"totals": dict(counts), "byShape": dict(kinds), "byTrigger": dict(features),
            "observed": dict(observed), "changedByProfileStatus": dict(statuses), "remaining": ranked}


def markdown(report, limit):
    t = report["totals"]
    lines = ["# YVP profile benchmark", "",
             f"Examined {t['profiles']:,} profiles. {t['profilesWithProbes']:,} have structural probes. "
             f"The edition-aware result differs in {t['changed']:,} of {t['probes']:,} probes.", "",
             "| Probe | Tested | Changed |", "|---|---:|---:|"]
    for key, counts in [*report["byShape"].items(), *sorted(report["byTrigger"].items())]:
        lines.append(f"| {key} | {counts['probes']:,} | {counts['changed']:,} |")
    observed = report["observed"]
    lines.extend(["", f"The edition-aware arm caught {observed.get('recordedOmissionsCaught', 0):,} recorded "
                  f"omissions. {observed.get('pointsReturningPrintedBridge', 0):,} point probes returned a "
                  f"printed bridge. {observed.get('changedChapterShiftProbes', 0):,} probes at explicit "
                  f"chapter-shifting mappings changed. {observed.get('leakedOutOfBoundsPoints', 0):,} "
                  "probes leaked an out-of-bounds target (including printed bridges). "
                  f"Both arms returned the same `unmapped` result for {observed.get('matchingAbstentions', 0):,} "
                  "probes. These are not counted as changes.", "",
                  "Each probe is unique per edition, direction and reference. Trigger rows overlap. "
                  "Both arms use the edition’s base as the reference system. Each probe compares base-only "
                  "resolution with a single profile hop in the relevant direction. The corpus contains every "
                  "recorded bridge, omission, mapping and chapter-count difference, their component points "
                  "and ranges around their boundaries. Changes measure resolver behavior against checked-in "
                  "structure. Text alignment requires independent witness verification.", "",
                  "## Highest-impact unresolved chapter differences", "",
                  "Ranked by unmapped single coordinates at chapter-maximum differences (abstaining "
                  "honestly as `unmapped` rather than leaking out-of-bounds targets). Each example "
                  "identifies a profile and an input for follow-up.", "",
                  "| Chapter | Direction | Profiles | Unresolved points | Example |", "|---|---|---:|---:|---|"])
    for row in report["remaining"][:limit or None]:
        ex = row["example"]
        lines.append(f"| {row['book']} {row['chapter']} | {row['direction']} | {row['profiles']} | "
                     f"{row['outOfBoundsPoints']:,} | {ex['profile']} · {ex['ref']} |")
    lines.extend(["", "Reproduce this table with `python3 tools/yvp/benchmark_profiles.py --format markdown`. "
                  "Use `--format json` for the complete ranking and counts by resolver status."])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=["json", "markdown"], default="json")
    parser.add_argument("--limit", type=int, default=20, help="Rows in the Markdown ranking (0 for all)")
    args = parser.parse_args()
    if args.limit < 0:
        parser.error("--limit must be nonnegative")
    report = benchmark(LinkaverseEngine.from_directories())
    print(markdown(report, args.limit) if args.format == "markdown" else json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
