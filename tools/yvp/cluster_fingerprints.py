#!/usr/bin/env python3
"""Group extracted YVP profiles by chapter-count fingerprint.

By default, prints a deterministic JSON worklist to stdout where the first
profile ID in lexical order represents each cluster. The fingerprint from
extract_profile.py covers per-chapter verse maxima; omissions, bridges, and
verse alignments still need edition-specific evidence.

Pass --markdown-out and/or --json-out to also emit a rich structural audit
report and full cluster metadata.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
PROFILES_DIR = REPO_ROOT / "registry/profiles"
FINGERPRINT_RE = re.compile(r"sha256:[0-9a-f]{64}")


def _load_validated_profiles(directory: Path) -> list[tuple[Path, dict[str, Any]]]:
    if not directory.is_dir():
        raise ValueError(f"{directory}: expected a profiles directory")

    loaded: list[tuple[Path, dict[str, Any]]] = []
    for path in sorted(directory.glob("yvp-*.json")):
        try:
            profile = json.loads(path.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ValueError(f"{path}: {exc}") from exc
        if not isinstance(profile, dict) or profile.get("id") != path.stem:
            raise ValueError(f"{path}: profile id must match the filename")
        fingerprint = profile.get("fingerprint")
        if not isinstance(fingerprint, str) or not FINGERPRINT_RE.fullmatch(fingerprint):
            raise ValueError(f"{path}: expected a SHA-256 fingerprint from extract_profile.py")
        loaded.append((path, profile))
    return loaded


def cluster_profiles(directory: Path) -> list[dict[str, Any]]:
    """Return a deterministic worklist sorted by fingerprint with lexical representatives."""
    groups: dict[str, list[str]] = {}
    for path, profile in _load_validated_profiles(directory):
        groups.setdefault(profile["fingerprint"], []).append(path.stem)

    return [
        {"fingerprint": fingerprint, "representative": members[0], "profiles": members}
        for fingerprint, members in sorted(groups.items())
    ]


def build_detailed_report(directory: Path) -> dict[str, Any]:
    """Build a detailed cluster report with base-scheme breakdown and sample overrides."""
    clusters: dict[str, list[dict[str, Any]]] = defaultdict(list)
    base_scheme_counts: Counter[str] = Counter()
    loaded = _load_validated_profiles(directory)

    for _path, data in loaded:
        fp = data["fingerprint"]
        base_scheme_counts[data.get("baseScheme", "unknown")] += 1
        overrides = data.get("maxVerseOverrides", {})
        override_count = sum(len(ch_map) for ch_map in overrides.values())
        clusters[fp].append(
            {
                "id": data["id"],
                "youversionId": data.get("externalIds", {}).get("youversion"),
                "abbreviation": data.get("abbreviation", ""),
                "language": data.get("language", ""),
                "baseScheme": data.get("baseScheme", ""),
                "canonType": data.get("canon", {}).get("type", ""),
                "overrideCount": override_count,
                "omissionCount": len(data.get("omissions", [])),
                "sampleOverrides": [
                    f"{book} {ch}={mv}"
                    for book, ch_map in sorted(overrides.items())[:5]
                    for ch, mv in sorted(ch_map.items(), key=lambda kv: int(kv[0]))[:3]
                ][:8],
            }
        )

    ordered = sorted(
        clusters.items(),
        key=lambda kv: (-len(kv[1]), kv[1][0]["baseScheme"], kv[1][0]["id"]),
    )

    cluster_list = []
    for idx, (fp, members) in enumerate(ordered, 1):
        rep = members[0]
        cluster_list.append(
            {
                "clusterId": f"cluster-{idx:03d}",
                "fingerprint": fp,
                "representative": rep["id"],
                "memberCount": len(members),
                "baseScheme": rep["baseScheme"],
                "canonType": rep["canonType"],
                "overrideCount": rep["overrideCount"],
                "sampleOverrides": rep["sampleOverrides"],
                "members": members,
            }
        )

    total_profiles = len(loaded)
    return {
        "generatedDate": date.today().isoformat(),
        "totalProfiles": total_profiles,
        "uniqueFingerprints": len(cluster_list),
        "dedupRatio": round(total_profiles / len(cluster_list), 2) if cluster_list else 0.0,
        "baseSchemeBreakdown": dict(base_scheme_counts.most_common()),
        "clusters": cluster_list,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# YouVersion Platform structural fingerprint clusters")
    lines.append("")
    lines.append(
        f"Generated on {report['generatedDate']} by `tools/yvp/cluster_fingerprints.py` "
        f"across **{report['totalProfiles']}** extracted YouVersion Platform profiles."
    )
    lines.append("")
    lines.append(
        "> Note: A shared fingerprint covers per-chapter verse maxima. "
        "Edition-specific omissions, verse bridges, and verse alignments still require their own evidence."
    )
    lines.append("")
    lines.append("## Summary")
    lines.append("")
    lines.append(f"- Extracted YVP profiles: **{report['totalProfiles']}**")
    lines.append(f"- Distinct structural fingerprints: **{report['uniqueFingerprints']}**")
    lines.append(f"- Deduplication factor: **{report['dedupRatio']}x**")
    lines.append(
        "- Detected base schemes: "
        + ", ".join(f"`{k}` ({v})" for k, v in report["baseSchemeBreakdown"].items())
    )
    lines.append("")
    lines.append("## Clusters (largest first)")
    lines.append("")
    lines.append("| Cluster | Bibles | Base | Canon | Overrides | Representative Bibles | Sample chapter diffs |")
    lines.append("|---|---:|---|---|---:|---|---|")

    for c in report["clusters"][:60]:
        reps = ", ".join(
            f"`{m['abbreviation']}` ({m['youversionId']}, {m['language']})"
            for m in c["members"][:5]
        )
        if c["memberCount"] > 5:
            reps += f" +{c['memberCount'] - 5} more"
        diffs = ", ".join(f"`{d}`" for d in c["sampleOverrides"][:4]) or "(exact scheme match)"
        lines.append(
            f"| `{c['clusterId']}` | {c['memberCount']} | `{c['baseScheme']}` | "
            f"`{c['canonType']}` | {c['overrideCount']} | {reps} | {diffs} |"
        )
    if len(report["clusters"]) > 60:
        lines.append("")
        lines.append(f"*(Showing top 60 of {len(report['clusters'])} clusters; see JSON output for full list.)*")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profiles-dir",
        type=Path,
        default=PROFILES_DIR,
        help="directory of extracted profiles (default: registry/profiles)",
    )
    parser.add_argument("--markdown-out", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)

    try:
        if args.markdown_out or args.json_out:
            report = build_detailed_report(args.profiles_dir)
            if args.markdown_out:
                args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
                args.markdown_out.write_text(render_markdown(report), encoding="utf-8")
            if args.json_out:
                args.json_out.parent.mkdir(parents=True, exist_ok=True)
                args.json_out.write_text(
                    json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8",
                )
        else:
            clusters = cluster_profiles(args.profiles_dir)
            print(json.dumps(clusters, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
