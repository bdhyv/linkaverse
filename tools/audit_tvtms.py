#!/usr/bin/env python3
"""Parse STEPBible TVTMS (CC BY 4.0) and cross-audit against Copenhagen Alliance.

Extracts the Expanded section of STEPBible's TVTMS file, normalizes references
to USFM 3-letter book codes, summarizes traditions and actions, and cross-checks
TVTMS Hebrew <-> English (KJV/Standard) mappings against Copenhagen Alliance's
eng.json <-> org.json.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

if __package__:
    from .copenhagen import REVISION, fetch_scheme
    from .standard_inputs import verified_bytes
else:
    from copenhagen import REVISION, fetch_scheme
    from standard_inputs import verified_bytes

TVTMS_REVISION = "5de0a47f35f0fc13dfe1430d104e5db8a4285f9c"
TVTMS_SHA256 = "c42cdfec1ae82d3e0c7e2f6a89d73bbed28ede4cf3fe18d5582626881e8d5c78"
TVTMS_RAW_URL = (
    f"https://raw.githubusercontent.com/STEPBible/STEPBible-Data/{TVTMS_REVISION}/Versification/"
    + urllib.parse.quote(
        "TVTMS - Translators Versification Traditions with Methodology for "
        "Standardisation for Eng+Heb+Lat+Grk+Others - STEPBible.org CC BY.txt"
    )
)

TVTMS_REF_RE = re.compile(
    r"^(?P<book>[1-4A-Za-z]{3})\.(?P<ch>\d+):(?P<v>\d+|Title)(?:!(?P<part>[a-z]+))?$"
)
CA_SPAN_RE = re.compile(
    r"^(?P<book>[A-Z0-9]{3})\s+(?P<ch>\d+):(?P<v1>\d+)(?:-(?P<v2>\d+))?$"
)


@dataclass(frozen=True)
class TvtmsRow:
    source_type: str
    traditions: tuple[str, ...]
    source_ref: str
    standard_ref: str
    action: str
    note: str


def normalize_tvtms_ref(raw: str) -> str | None:
    m = TVTMS_REF_RE.match(raw.strip())
    if not m:
        return None
    book = m.group("book").upper()
    ch = int(m.group("ch"))
    v_raw = m.group("v")
    part = m.group("part") or ""
    if v_raw == "Title":
        return f"{book} {ch}:0"
    return f"{book} {ch}:{int(v_raw)}{part}"


def parse_tvtms_expanded(text: str) -> list[TvtmsRow]:
    rows: list[TvtmsRow] = []
    in_expanded = False
    for line in text.splitlines():
        if line.startswith("SourceType\tSourceRef\tStandardRef"):
            in_expanded = True
            continue
        if not in_expanded:
            continue
        if line.startswith("#DataEnd(Expanded)"):
            break
        parts = line.split("\t")
        if len(parts) < 4:
            continue
        src_type = parts[0].strip()
        if not src_type or src_type.startswith("'") or src_type.startswith("#"):
            continue
        src_ref = parts[1].strip()
        std_ref = parts[2].strip()
        action = parts[3].strip()
        note = parts[6].strip() if len(parts) > 6 else ""
        traditions = tuple(t.strip() for t in src_type.split("+") if t.strip())
        rows.append(TvtmsRow(src_type, traditions, src_ref, std_ref, action, note))
    return rows


def expand_ca_eng_to_org(eng_json: dict[str, Any]) -> dict[str, str]:
    """Expand Copenhagen Alliance eng.json mappedVerses (eng -> org) to single verses."""
    out: dict[str, str] = {}
    for src_raw, dst_raw in eng_json.get("mappedVerses", {}).items():
        ms = CA_SPAN_RE.match(src_raw.strip())
        md = CA_SPAN_RE.match(dst_raw.strip())
        if not ms or not md:
            continue
        sv1 = int(ms.group("v1"))
        sv2 = int(ms.group("v2")) if ms.group("v2") else sv1
        dv1 = int(md.group("v1"))
        dv2 = int(md.group("v2")) if md.group("v2") else dv1
        if (sv2 - sv1) != (dv2 - dv1):
            continue
        for i in range(sv2 - sv1 + 1):
            out[f"{ms.group('book')} {ms.group('ch')}:{sv1 + i}"] = (
                f"{md.group('book')} {md.group('ch')}:{dv1 + i}"
            )
    return out


def cross_audit_hebrew_vs_ca_eng(
    rows: list[TvtmsRow],
    eng_json: dict[str, Any],
) -> dict[str, Any]:
    """Compare TVTMS Hebrew <-> Standard (English) rows against Copenhagen Alliance eng.json."""
    ca_eng_to_org = expand_ca_eng_to_org(eng_json)

    # Collect TVTMS Hebrew -> Standard mappings (only clean single-verse rows)
    tvtms_eng_to_heb: dict[str, list[str]] = defaultdict(list)
    tvtms_nt_greek_to_eng: list[dict[str, str]] = []

    for row in rows:
        if "Hebrew" in row.traditions and row.action not in ("Concatenation", "Concatenation*"):
            heb = normalize_tvtms_ref(row.source_ref)
            eng = normalize_tvtms_ref(row.standard_ref)
            if heb and eng and heb != eng:
                if heb not in tvtms_eng_to_heb[eng]:
                    tvtms_eng_to_heb[eng].append(heb)
        if ("Greek" in row.traditions or "NRSV" in row.traditions) and any(
            row.source_ref.startswith(p)
            for p in ("Act.19:", "2Co.13:", "3Jn.1:", "Rev.12:", "Rev.13:", "Rom.14:", "Rom.16:")
        ):
            tvtms_nt_greek_to_eng.append(
                {
                    "tradition": row.source_type,
                    "source": row.source_ref,
                    "standard": row.standard_ref,
                    "action": row.action,
                }
            )

    agreed: list[tuple[str, str]] = []
    split_in_tvtms_single_in_ca: list[dict[str, Any]] = []
    missing_in_ca: list[dict[str, Any]] = []
    disagreed: list[dict[str, Any]] = []

    for eng_ref, heb_refs in sorted(tvtms_eng_to_heb.items()):
        # Ignore subverse-marked standard refs for base 1:1 comparison, track separately
        ca_target = ca_eng_to_org.get(eng_ref)
        if len(heb_refs) > 1:
            split_in_tvtms_single_in_ca.append(
                {"eng": eng_ref, "tvtms_heb": heb_refs, "ca_org": ca_target}
            )
            continue
        heb_ref = heb_refs[0]
        if ca_target is None:
            missing_in_ca.append({"eng": eng_ref, "tvtms_heb": heb_ref})
        elif ca_target == heb_ref:
            agreed.append((eng_ref, heb_ref))
        else:
            disagreed.append({"eng": eng_ref, "tvtms_heb": heb_ref, "ca_org": ca_target})

    # Check mappings present in CA eng.json that TVTMS Hebrew does not list
    tvtms_keys = set(tvtms_eng_to_heb.keys())
    only_in_ca: list[dict[str, str]] = []
    for eng_ref, org_ref in sorted(ca_eng_to_org.items()):
        if eng_ref != org_ref and eng_ref not in tvtms_keys:
            # Skip deuterocanon books not covered by TVTMS Hebrew OT
            book = eng_ref.split()[0]
            if book in {"DAG", "ESG", "BAR", "S3Y", "SUS", "BEL", "TOB", "JDT", "WIS", "SIR", "1MA", "2MA", "1ES", "2ES"}:
                continue
            only_in_ca.append({"eng": eng_ref, "ca_org": org_ref})

    return {
        "agreed_count": len(agreed),
        "split_in_tvtms": split_in_tvtms_single_in_ca,
        "missing_in_ca": missing_in_ca,
        "disagreed": disagreed,
        "only_in_ca_ot_nt": only_in_ca,
        "nt_greek_samples": tvtms_nt_greek_to_eng,
    }


def render_markdown(rows: list[TvtmsRow], cross: dict[str, Any]) -> str:
    tradition_counts = Counter(t for r in rows for t in r.traditions)
    action_counts = Counter(r.action for r in rows)

    lines: list[str] = []
    lines.append("# STEPBible TVTMS cross-audit against Copenhagen Alliance")
    lines.append("")
    lines.append(
        f"Generated on {date.today().isoformat()} by `tools/audit_tvtms.py` from STEPBible TVTMS "
        f"at `{TVTMS_REVISION}` (CC BY 4.0) and `nida-institute/versification` at `{REVISION}` (`eng.json`)."
    )
    lines.append("")
    lines.append("## TVTMS corpus overview")
    lines.append("")
    lines.append(f"- Expanded table rows parsed: **{len(rows):,}**")
    lines.append(f"- Distinct tradition tags: **{len(tradition_counts)}**")
    lines.append(
        "- Top traditions: "
        + ", ".join(f"`{k}` ({v:,})" for k, v in tradition_counts.most_common(12))
    )
    lines.append(
        "- Top actions: "
        + ", ".join(f"`{k}` ({v:,})" for k, v in action_counts.most_common(8))
    )
    lines.append("")
    lines.append("## Hebrew (MT) <-> English cross-check (`TVTMS` vs Copenhagen Alliance `eng.json`)")
    lines.append("")
    lines.append("| Comparison bucket | Count |")
    lines.append("|---|---:|")
    lines.append(f"| Exact verse-level agreement | {cross['agreed_count']:,} |")
    lines.append(f"| Multi-verse split in TVTMS (1:N not expressible in `.vrs`) | {len(cross['split_in_tvtms'])} |")
    lines.append(f"| Direct disagreements | {len(cross['disagreed'])} |")
    lines.append(f"| Present in TVTMS Hebrew, missing from CA `eng.json` | {len(cross['missing_in_ca'])} |")
    lines.append(f"| Present in CA `eng.json` (66-book), absent from TVTMS Hebrew | {len(cross['only_in_ca_ot_nt'])} |")
    lines.append("")

    if cross["split_in_tvtms"]:
        lines.append("### One-to-many splits in TVTMS vs single mapping in CA `eng.json`")
        lines.append("")
        for item in cross["split_in_tvtms"]:
            hebs = ", ".join(f"`{h}`" for h in item["tvtms_heb"])
            lines.append(
                f"- `{item['eng']}` -> TVTMS: {hebs} | CA `eng.json`: `{item['ca_org']}`"
            )
        lines.append("")

    if cross["disagreed"]:
        lines.append(f"### Direct disagreements ({len(cross['disagreed'])})")
        lines.append("")
        for item in cross["disagreed"][:40]:
            lines.append(
                f"- `{item['eng']}`: TVTMS=`{item['tvtms_heb']}` vs CA `eng.json`=`{item['ca_org']}`"
            )
        if len(cross["disagreed"]) > 40:
            lines.append(f"- ... and {len(cross['disagreed']) - 40} more.")
        lines.append("")

    if cross["missing_in_ca"]:
        lines.append(
            f"### Present in TVTMS Hebrew, missing from CA `eng.json` ({len(cross['missing_in_ca'])})"
        )
        lines.append("")
        for item in cross["missing_in_ca"][:40]:
            lines.append(f"- `{item['eng']}` -> `{item['tvtms_heb']}`")
        if len(cross["missing_in_ca"]) > 40:
            lines.append(f"- ... and {len(cross['missing_in_ca']) - 40} more.")
        lines.append("")

    if cross["only_in_ca_ot_nt"]:
        lines.append(
            f"### Present in CA `eng.json` (66-book), absent from TVTMS Hebrew ({len(cross['only_in_ca_ot_nt'])})"
        )
        lines.append("")
        for item in cross["only_in_ca_ot_nt"][:30]:
            lines.append(f"- `{item['eng']}` -> `{item['ca_org']}`")
        if len(cross["only_in_ca_ot_nt"]) > 30:
            lines.append(f"- ... and {len(cross['only_in_ca_ot_nt']) - 30} more.")
        lines.append("")

    if cross["nt_greek_samples"]:
        lines.append("### Key New Testament Greek/NRSV vs English-KJV mappings in TVTMS")
        lines.append("")
        lines.append("Copenhagen Alliance `eng.json` has zero New Testament `mappedVerses` entries; TVTMS records these explicitly:")
        lines.append("")
        for item in cross["nt_greek_samples"][:30]:
            lines.append(
                f"- `{item['tradition']}`: `{item['source']}` -> `{item['standard']}` (`{item['action']}`)"
            )
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cache-dir",
        type=Path,
        default=Path(".cache"),
        help="Cache directory for downloaded datasets.",
    )
    parser.add_argument(
        "--markdown-out",
        type=Path,
        default=None,
        help="Write Markdown cross-audit report to this path.",
    )
    parser.add_argument("--offline", action="store_true", help="Require both datasets in the cache.")
    args = parser.parse_args(argv)

    tvtms_path = args.cache_dir / "stepbible/tvtms.txt"
    try:
        eng = fetch_scheme("eng", args.cache_dir / "copenhagen-alliance", offline=args.offline)
        tvtms_text = verified_bytes(TVTMS_RAW_URL, tvtms_path, TVTMS_SHA256, offline=args.offline).decode("utf-8")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    rows = parse_tvtms_expanded(tvtms_text)
    cross = cross_audit_hebrew_vs_ca_eng(rows, eng)
    md = render_markdown(rows, cross)

    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(md, encoding="utf-8")
    else:
        sys.stdout.write(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
