# Resolver invariant audit

Run the full audit from a checkout with Python 3 and Node 22. Use `--node ID` to reproduce one scheme or profile and its conformance cases.

```sh
mkdir -p .cache
python3 tools/check_invariants.py --failures .cache/invariant-findings.jsonl
```

The summary counts check invocations. The optional JSONL file contains every finding with the source, destination, reference and check name. Exit code 1 means at least one invariant failed. The normal repository gate and CI also run curated conformance cases. CI runs this checker separately on an NT-only edition.

## Coverage

The corpus covers all seven compiled schemes and 1,485 translation profiles, testing both sides of explicit mapping rules, all covered points, printed bridges, omissions, changes in chapter maxima, and neighboring multi-verse windows. It includes the full conformance corpus and five fixed common-passage references in both directions between each node and Original. These examples are fixtures without traffic measurements.

Structural differences are enumerated on the direct child/parent edge that introduces them. Multi-hop paths are exercised by the passage and conformance cases. For each parent and excluded book, the scan covers all numbered positions in that book and full-chapter ranges. Profiles with identical unconditional book exclusion share this exhaustive check, with a separate membership probe for each profile. A profile with an explicit inverse mapping from that excluded book receives the complete book scan.

Python resolves each input first. A persistent Node process independently compares TypeScript and browser outputs with the Python status, target spans, fallback and hop trace. The checker tests target ordering using the destination book table, chapter, verse and part. For exact or renumbered results it resolves each returned span back and compares the entire point sequence when the reverse result also claims to be exact or renumbered. A separate check derives one-to-one pairs directly from declared rules and tests each pair in both directions, even when resolution returns an empty or lossy result.

## Terminal bridge bounds on 2026-12-17

The checker now tests both endpoints of every returned span against the
destination chapter limits, including printed bridges. Running that check on
`8e5a962` exposed 4,086 out-of-bounds spans. After the
[terminal bridge corrections](yvp-terminal-bounds.md) the same check found
zero across 712,556 forward probes. The [profile benchmark](yvp-profile-benchmark.md)
also removed its bridge exemption: 4,081 probes with at least one bad target
became zero. It counts affected probes, not individual spans.

The 94 target-order findings are identical to `8e5a962` including multiplicity.
The full scan still exits 1 for those findings. There were no parity, exception,
round-trip or declared-bijection failures.

## Results on 2026-12-01

The scan on catalog revision `6871b26` exposed a missing NT-only canon check in the Python loader. After the fix, all three runtimes completed the corpus with zero exceptions and zero parity differences.

| Check | Count |
|---|---:|
| Forward references and ranges | 712,697 |
| Reverse resolutions used to check round trips | 377,127 |
| Full round trips compared | 302,453 |
| Directions tested against explicit one-to-one pairs | 59,802 |

The three engines agree on the following outstanding findings. Counts describe failed checks and can overlap at the same coordinate.

| Invariant | Initial (`6871b26`) | After initial patches | Current (`2026-12-04`) | Notes |
|---|---:|---:|---:|---|
| Declared one-to-one pair | 133 | 0 | 0 | All `60,340` declared bijection directions clean across all 7 schemes and 1,485 profiles. |
| Round trip | 572 | 535 | 0 | Zero round-trip failures across `81,497` checked round trips (`710,135` forward checks, `140,303` reverse checks; previously fabricated out-of-bounds and unaligned recension hits now abstain honestly as `unmapped`). |
| Target order | 194 | 197 | 88 | 78 base-scheme alerts plus 10 Byzantine `ROM` 14/16 doxology profile alerts (`web`, `yvp-143-nrt`, `yvp-385-cars`, `yvp-840-cars-a`, `yvp-853-cars-t`). Every remaining alert is a verified ancient textual transposition (`DAN`/`DAG` 3 Song of the Three, LXX `EXO` 20-21 and `DEU` 5, LXX `1KI` 20-21, LXX `JER` 25-51, Byzantine `ROM` 14/16 doxology). |

All 60 scholarly disputes under `data/disputes/` (including every base-scheme invariant dispute) are closed and indexed in [`docs/DISPUTES.md`](../DISPUTES.md). Any contributor or agent with new witness evidence may append a `challenged` or `reopened` event under the symmetric appeal policy in `spec/dispute-policy.json`.
