# Chapter limits must include the end of a printed bridge

On 2026-12-17 the structural audit at `8e5a962` found **825 chapters in 610
profiles** (565 language tags) where the final printed range continued beyond
the edition's chapter maximum. The fixes restore 866 numbered positions.

For example, `yvp-1005-apeant` recorded both `1CO 5:12-13` and a chapter
maximum of 12. A link *to* the edition found the printed block, but expanding
`1CO 5:13-6:1` *from* the edition skipped straight to `1CO 6:1`. With a maximum
of 13 the same query includes `1CO 5:13` and `1CO 6:1`.

## Evidence and limits

This is a `tier_0_mechanical` correction to structural metadata only. The
evidence is the edition's own `bridges` entry at `8e5a962`, collected by the
[NT boundary](yvp-nt-boundary-verification.md), [full Bible](yvp-full-bible-omissions.md),
[NT catalog](yvp-nt-catalog-omissions.md) and [HTB/JCB](yvp-htb-jcb-bridge-sweep.md)
marker sweeps. A YVP `/index` maximum can represent the start (`v`) of the
last printed unit. Its inclusive end (`ev` or a hyphenated marker) is also
numbered. Each change requires an explicit range whose start equals the old
effective maximum. A short chapter alone proves nothing.

- 821 endpoints match the compiled base maximum, so the override is redundant.
- Three HTB chapters remain shorter than `org`: `1SA 21:14-15`, `JOB 38:37-38`
  and `NUM 17:12-13`. They stop at 15, 38 and 13 respectively.
- `yvp-3295-knt` prints `MRK 9:50-51` beyond the `eng` maximum of 50.
  `MRK 9:51` remains unmapped toward `eng`. No counterpart was inferred.

No printed labels, omissions, mapping rules or text-review records changed.
A bridge is not proof that every clause is present. The
[critical-text bridge question](../../data/disputes/cross-edition/nt-critical-text-bridges.json)
remains open. Triage still excludes the same 223 reviewed profile-chapters.
The change from 19,483 to 19,334 grouped work items is regrouping, not
149 completed text reviews.

## Fingerprints

For 589 profiles the original count table reconstructed from the canon, base
and overrides reproduced its SHA-256 exactly. Those fingerprints were
recomputed after correction. In 21 custom profiles the old hash did not
reproduce. In particular, sparse overrides need not encode where a partial
book ends. These profiles retain the source digest pending a fresh `/index`
comparison; do not use the reconstructed base tail as evidence of coverage.
Their YVP IDs are 266, 288, 519, 522, 597, 929, 1116, 1271, 1280, 1295,
1375, 1482, 1572, 1739, 2394, 2530, 2544, 2571, 3295, 3508 and 3574.

## Reproduction and safeguards

Run `python3 tools/yvp/bridge_bounds.py` for a read-only check. To replay the
diff, point `--profiles-dir` at a disposable copy of the `8e5a962` profiles.
`--apply` writes the corrections after validating the whole input set. It
rejects overlapping ranges, missing chapters and starts that conflict with
the index. Running it a second time reports zero changes.

The repository gate now rejects bridges beyond the edition maximum. The
[regression suite](../../conformance/v1/yvp-terminal-bounds.json) covers all 29
distinct affected marker patterns, including ranges starting inside a bridge,
spanning a whole chapter and extending beyond the destination scheme.
The before/after check verified 1,690 in-base members against their printed
units and 1,374 source ranges starting at the first and last positions of
each of the 687 bridges with a following chapter. The other 138 bridges
terminate books.
