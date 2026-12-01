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

## Results on 2026-12-01

The scan on catalog revision `6871b26` exposed a missing NT-only canon check in the Python loader. After the fix, all three runtimes completed the corpus with zero exceptions and zero parity differences.

| Check | Count |
|---|---:|
| Forward references and ranges | 712,697 |
| Reverse resolutions used to check round trips | 377,127 |
| Full round trips compared | 302,453 |
| Directions tested against explicit one-to-one pairs | 59,802 |

The three engines agree on the following outstanding findings. Counts describe failed checks and can overlap at the same coordinate.

| Invariant | Initial (`6871b26`) | After scheme patches | Example |
|---|---:|---:|---|
| Declared one-to-one pair | 133 | 0 | Resolved by patching `eng` `S3Y` root targets and `rso` `DAN 3:24-90 -> S3Y 1:1-67`. |
| Round trip | 572 | 535 | English `ESG 5:12` goes to Original `ESG 5:2` and returns as English `ESG 5:11`. |
| Target order | 194 | 197 | Original `ESG 1:21-23` returns English `ESG 1:38-39` followed by `ESG 1:23` (+3 canonical `rso` `DAN 3` -> `S3Y`/`DAN` book-order crossings). |

Remaining cases need investigation of mapping overlap, source bounds, target canon and intentional transpositions. Preserve the ordering of the underlying witnesses when assessing a reported reversal. Each mapping change requires its own provenance.
