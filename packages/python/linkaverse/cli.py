"""Command-line interface for Linkaverse."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .resolver import LinkaverseEngine, _default_repo_root


def cmd_map(args: argparse.Namespace) -> int:
    engine = LinkaverseEngine.from_directories()
    result = engine.resolve(args.ref, args.source, args.target)
    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
    else:
        targets = ", ".join(t.format() for t in result.targets) or "(none)"
        print(f"{result.source} {result.source_ref} -> {result.target} {targets} [{result.status}]")
        if result.fallback:
            print(f"  fallback: {result.fallback.ref} ({result.fallback.kind})")
        if result.note:
            print(f"  note: {result.note}")
    return 0


def cmd_schemes(_args: argparse.Namespace) -> int:
    engine = LinkaverseEngine.from_directories()
    print("Schemes:", ", ".join(sorted(engine.schemes.keys())))
    print("Profiles:", ", ".join(sorted(engine.profiles.keys())))
    return 0


def matches_fallback(result, expected: dict) -> bool:
    fallback = result.fallback
    if "fallbackRef" in expected and (fallback.ref if fallback else None) != expected["fallbackRef"]:
        return False
    if "fallback" not in expected:
        return True
    detail = expected["fallback"]
    return (fallback is not None and fallback.ref == detail["ref"]
            and ("inFootnote" not in detail or fallback.in_footnote is detail["inFootnote"]))


def cmd_conformance(args: argparse.Namespace) -> int:
    engine = LinkaverseEngine.from_directories()
    suite_dir = args.suite_dir or (_default_repo_root() / "conformance/v1")
    total = 0
    failed = 0
    for path in sorted(suite_dir.glob("*.json")):
        suite = json.loads(path.read_text(encoding="utf-8"))
        for case in suite["cases"]:
            total += 1
            res = engine.resolve(case["sourceRef"], case["source"], case["target"])
            got_targets = [t.format() for t in res.targets]
            exp = case["expected"]
            ok = res.status == exp["status"] and got_targets == exp["targets"] and matches_fallback(res, exp)
            if not ok:
                failed += 1
                print(f"FAIL {case['id']}:")
                print(f"  expected: {exp}")
                print(f"  got:      status={res.status} targets={got_targets} fallback={res.fallback}")
    if not total:
        print("Conformance: no cases found.", file=sys.stderr)
        return 1
    print(f"Conformance: {total - failed}/{total} passed.")
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="linkaverse", description="Linkaverse versification CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_map = sub.add_parser("map", help="Resolve a verse reference between two schemes or profiles.")
    p_map.add_argument("ref", help="Reference in USFM format, e.g. 'PSA 22:31'")
    p_map.add_argument("--from", dest="source", required=True, help="Source scheme or profile id")
    p_map.add_argument("--to", dest="target", required=True, help="Target scheme or profile id")
    p_map.add_argument("--json", action="store_true", help="Output full ResolutionResult JSON")
    p_map.set_defaults(func=cmd_map)

    p_schemes = sub.add_parser("schemes", help="List available schemes and translation profiles.")
    p_schemes.set_defaults(func=cmd_schemes)

    p_conf = sub.add_parser("conformance", help="Run the language-agnostic conformance suite.")
    p_conf.add_argument("--suite-dir", type=Path, default=None)
    p_conf.set_defaults(func=cmd_conformance)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
