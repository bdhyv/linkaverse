# Reconciling YouVersion index counts

The [second replay](yvp-index-replay.md) on 2026-12-24 resolved the last
three discrepancies and found seven hidden partial-book tails. All 1,480
registered YVP editions now reproduce their **effective** fingerprints. This
does not certify the current live catalog; [Tampuan](yvp-tampuan-notices.md)
in particular has different raw and effective limits.

After [replaying all 46 indexes](yvp-index-tails.md) earlier that day, 1,477
of 1,480 editions reproduced their fingerprints. The 43 corrected editions retain all 438
curated records; checking every removed position in both directions and
within the same edition returned no targets in 154,149 probes.

At `2fd75bb`, 1,434 of 1,480 registered YVP editions reproduced their recorded
index fingerprint from the canon, base scheme and sparse overrides. The
46 discrepancies used English (42),
Vulgate (2), Original (1) or Russian Synodal (Canonical) (1, `rsc`)
as their base. They contained 489 existing bridge, omission, mapping and
abstention records. Re-extraction alone cannot replace those decisions.

This is a structural audit, not a verse comparison. A mismatch does **not**
tell us which chapter changed. A match is also insufficient to prove the
table is complete; [HTB illustrates why](yvp-joel-bounds.md).

## Read-only checks

```sh
# List the current discrepancies offline, in profile ID order.
python3 tools/yvp/index_audit.py

# Inspect a particular edition, even one that reproduces the stored digest.
python3 tools/yvp/index_audit.py --bible-id 75

# Compare a new structural draft. Abbreviations can change; match the numeric ID.
python3 tools/yvp/index_audit.py --draft .cache/yvp/drafts/yvp-823-vulg.json --bible-id 823

# With YVP_APP_KEY in the environment: one /index request per selected ID.
python3 tools/yvp/index_audit.py --live --bible-id 823
python3 tools/yvp/index_audit.py --live --limit 3
```

The tool writes JSON to stdout only. `--live` requires an explicit ID or
positive limit; it never fetches passages. A failed request, empty index,
wrong edition ID or inconsistent draft stops the comparison. A successful
report may contain differences. The repository gate, not this reporting
command, determines whether a change may ship.

## Reading a comparison

- `recorded` is the profile fingerprint. `reconstructed` is the effective
  registry count table restricted to its canon, without trailing zero slots.
  `observed` comes from the supplied draft or the new index.
- `bridgeAdjusted` uses the edition's existing printed bridge ends **only**
  when an observed maximum equals the opening position. `terminalExtensions`
  lists each such adjustment. `bridgeConflicts` require marker review; do not
  treat an adjusted match as independent confirmation of a printed bridge.
- `chapterDifferences` compares the registry to the adjusted table in books
  present on both sides. `null` means the chapter lies beyond the table;
  `0` means an internal gap. Entire books appear in `registryOnlyBooks` or
  `observedOnlyBooks` rather than hundreds of chapter rows.

## Closing an item

`python3 tools/validate_repo.py` compares **both** fingerprints per ID to
the discrepancy ledger. New discrepancies, changed receipts and stale entries
fail validation. Do not regenerate the ledger to silence a failure. Obtain
edition-specific evidence, document it, fix only the supported coordinates,
and remove the corresponding entry once the table reproduces the fingerprint.
Rebuild derived artifacts and rerun triage, validation and resolver invariants.
Do not infer alignments from a matching count or mark a chapter reviewed.
