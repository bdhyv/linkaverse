# Resolver invariant audit

Run the full audit from a checkout with Python 3 and Node 22. Use `--node ID` to reproduce one scheme or profile and its conformance cases.

```sh
mkdir -p .cache
python3 tools/check_invariants.py --failures .cache/invariant-findings.jsonl
```

The optional JSONL file contains each failure with the source, destination, reference and check name. Exit code 1 means at least one check failed. CI runs the full catalog, not just a sample edition.

## Cross-SDK checks (2026-12-24)

The Python/Node/browser scan passed 712,761 forward checks, 139,059 reverse
resolutions, 82,677 round trips, 273,432 invalid-source checks and 61,198
declared bijection directions. All 94 pinned reading-order sequences matched.

The [SDK test commands](../../README.md#sdks) also compare each bundle reader
against a smaller Python-generated corpus, in both full and compact mode.
`python3 tools/sdk_probes.py --summary` reports the current size. At this
snapshot there are 32,342 distinct requests across all 1,490 profiles and
seven schemes, covering all eight statuses. The tests also check the 1,480
numeric Bible IDs, including those shared with a curated counterpart.

Inputs include both directions of literal rules and omissions, a bridge's
last point in the parent and its full printed range in the edition, root
paths and one out-of-bounds input per edition. The tests compare ordered
targets, fallback details and the entire hop trace; notes are deliberately
absent from compact data. Generated results travel through a pipe and are not
committed. They detect implementation drift, **not** errors shared by every
runtime. The independently reviewed `conformance/v1` vectors remain separate.

## Source bounds (2026-12-17)

At `87bb1fe`, 1,031 profiles had a chapter shorter than their base. Across
182,125 parent positions above those profile maxima, Python returned `exact`
182,054 times **from the shorter edition**. Of those false identities,
154,235 were in chapters with a recorded maximum of zero. These are synthetic
probes, not a count of end-user links. No edition data was changed.

CI now derives those 182,125 negative inputs from profile overrides plus
91,160 excluded-book probes. All 273,285 must abstain before any hop in
Python, TypeScript and the browser. The [shared vectors](../../conformance/v1/source-bounds.json)
exercise all six runtimes, including same-edition links, an interior gap,
chapter overflow, valid adjacent verses, subverses and reverse mappings.

The pre-fix and corrected Python engines produced identical complete results
on 709,837 in-bounds forward probes (including duplicate conformance inputs).
The full three-runtime scan, counting each pinned reading-order case once,
passed 712,580 forward checks, 82,671 round trips and 61,198 declared
bijection directions. The [profile benchmark](yvp-profile-benchmark.md)
now compares both arms even when the base lacks the input chapter. For
example, a link from `eng MRK 9:51` cannot address the KNT bridge because
the input itself is outside `eng`; `eng MRK 9:50` still reaches the bridge.

## Reading order (2026-12-17)

The resolver returns spans in source reading order. For example, `rsc ROM 14:25-15:1` maps to `org ROM 16:26-27` followed by `ROM 15:1`. Sorting numerically would change the passage. No runtime, rule or dispute decision changed in this audit.

At `229ade7` the strict sort check reported 94 such ranges. The gate now **requires** each of these exact sequences: 93 [new vectors](../../conformance/v1/witness-order.json) and the existing [Ethiopian Exodus case](../../conformance/v1/ethiopian-custom-bounds.json). The 78 scheme cases have 11 active human decisions under `data/disputes/`. The 16 profile cases use eight editions' own cited Romans overrides, documented for [WEB](web-profile.md), [WEBUS](yvp-geneva-webus-triage.md), [WMB/WMBBE](yvp-english-wmb-kjv-asv.md) and [four Russian-base profiles](yvp-nt-boundary-verification.md).

`tools/witness_order.py` independently expands the literal rules in each direction, including `JER 49:34a/b`. The projected points must match the vector with no duplicates. An appeal, missing evidence or a change to a rule that invalidates a vector stops the check. A match requires the exact source, destination, input range, status, ordered target spans and no fallback. Sorting, dropping or duplicating a span fails. A new reversal fails even in the same chapter. Bounds, parity and round-trip checks still run.

The full audit passed 712,556 forward checks, 141,866 reverse resolutions, 82,666 round trips and 61,198 declared bijection directions. `verifiedWitnessOrderByEdge` accounts for all 94 windows (80 renumbered, 14 partial). Structural probes that also have witness vectors run once. To reproduce the original 94 `target-order` findings, including the nonzero exit code, run:

```sh
python3 tools/check_invariants.py --strict-order --failures .cache/strict-order.jsonl
```

## Coverage

The corpus covers all seven compiled schemes and 1,490 translation profiles, testing both sides of explicit mapping rules, all covered points, printed bridges, omissions, changes in chapter maxima, and neighboring multi-verse windows. It includes the full conformance corpus and five fixed common-passage references in both directions between each node and Original. These examples are fixtures without traffic measurements.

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
The strict scan exits 1 for those findings. There were no parity, exception,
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

All 60 scholarly disputes at that snapshot (including every base-scheme invariant dispute) were closed. See [`docs/DISPUTES.md`](../DISPUTES.md) for current decisions and open questions. Any contributor or agent with new witness evidence may append a `challenged` or `reopened` event under the symmetric appeal policy in `spec/dispute-policy.json`.
