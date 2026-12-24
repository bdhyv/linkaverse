# Offline YVP index reconciliation

Run `python3 tools/yvp/reconcile_index.py` from the repository root. It prints
JSON to stdout, including one item per [pinned discrepancy](../data/yvp/index-discrepancies.json)
in profile ID order. It needs no API key, makes no requests and has no write
mode. An empty cache still produces the full worklist with `missing_draft`
and the number of curated records at stake in each edition.

## Evidence needed

Use the existing pair produced by `tools/yvp/extract_profile.py` for a refresh:

- `.cache/yvp/drafts/yvp-<numeric-id>-<slug>.json` — structural draft.
- `.cache/yvp/tasks/yvp-<numeric-id>-<slug>.json` — matching extractor packet.

For an isolated batch, pass `--drafts-dir PATH --tasks-dir PATH`. The default
task directory is `tasks` beside the drafts directory. To replay a registry
snapshot, supply `--profiles-dir PATH --ledger PATH` and use the corresponding
compiled schemes. The **entire** discrepancy set and both digests per edition
must match the ledger or the command fails without printing a partial report.
Do not regenerate the ledger to bypass a failure.

The registry abbreviation can change. The filename, draft ID and abbreviation
must agree with each other, the numeric ID and language must identify the
registered edition, and the draft must reproduce its fingerprint. The tool
checks the draft's own marker bounds and rejects curated rules in refresh
drafts. Sparse draft chapter numbers and maxima are limited to four digits
before expansion. The task must match the draft's ID, language, scheme,
fingerprint and recomputed prefilter. These are consistency checks, not proof
of when or where the pair was obtained. Confirm extraction provenance separately.

## Reading `statusCounts` and `items`

A successful command means the report ran, not that any discrepancy is resolved.
Missing, ambiguous, invalid or mismatched inputs block only their own row.
For `ambiguous_drafts`, isolate one matching pair; the tool never picks by
modification time. For `stale_draft_fingerprint` or `stale_prefilter`, check
the original pair and scheme revision. For an unpaired draft, the existing
[single-edition audit](audits/yvp-index-reconciliation.md) can inspect counts
without verifying a task packet.

For a checked pair, start with the first applicable review:

- `review_decisions`: inspect `bridgeConflicts`, `decisionConflicts`,
  `newBridges` and `newOrChangedOmissions`. Array indexes are zero-based in
  the registry profile. Omission anchors and mapping sources use the adjusted
  edition bounds; mapping targets use the **registry** base. Abstentions are
  checked on each declared side. Missing draft markers do not revoke decisions.
- `review_canon_or_base`: verify whole-book differences and scheme choice
  before interpreting individual chapters.
- `review_terminal_bridges`: the draft reproduces the recorded counts and
  existing printed bridge ends explain the difference from the registry.
  Verify the markers independently.
- `review_recorded_fingerprint`: the adjusted table matches the registry,
  but the draft does not explain the old receipt. Check extraction history.
- `review_chapter_bounds`: the recorded receipt matches the draft before
  or after bridge adjustment. Inspect `chapterDifferences` for missing tails
  (`null`), internal gaps (`0`) and changed maxima.
- `review_unexplained_drift`: neither receipt explains the adjusted difference.
  Seek independent edition-specific evidence.

Review all fields even when a higher-priority status applies. Counts cannot
verify mappings or prove completeness. Never copy a draft over a profile,
replace a fingerprint to make it match, or retire a discrepancy on this
report alone. Follow the [closure checks](audits/yvp-index-reconciliation.md#closing-an-item).
