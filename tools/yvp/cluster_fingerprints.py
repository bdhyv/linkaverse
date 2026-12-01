#!/usr/bin/env python3
"""Cluster extracted YouVersion Platform TranslationProfiles by structural fingerprint.

Groups all registry/profiles/yvp-*.json files that share an identical chapter/verse
count SHA-256 fingerprint so swarm verification runs once per unique structural
pattern rather than repeating work across hundreds of identical Bibles.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]


def cluster_profiles(profiles_dir: Path) -> dict[str, Any]:
    clusters: dict[str, list[dict[str, Any]]] = defaultdict(list)
    base_scheme_counts: Counter[str] = Counter()
    total_profiles = 0

    for path in sorted(profiles_dir.glob("yvp-*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        total_profiles += 1
        fp = data.get("fingerprint") or "missing"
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
                "memberCount": len(members),
                "baseScheme": rep["baseScheme"],
                "canonType": rep["canonType"],
                "overrideCount": rep["overrideCount"],
                "sampleOverrides": rep["sampleOverrides"],
                "members": members,
            }
        )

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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--profiles-dir",
        type=Path,
        default=REPO_ROOT / "registry/profiles",
    )
    parser.add_argument("--markdown-out", type=Path, default=None)
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args(argv)

    report = cluster_profiles(args.profiles_dir)
    md = render_markdown(report)
    if args.markdown_out:
        args.markdown_out.parent.mkdir(parents=True, exist_ok=True)
        args.markdown_out.write_text(md, encoding="utf-8")
    else:
        sys.stdout.write(md)

    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
