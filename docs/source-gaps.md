# Source gap reconciliation

`sourceGap` means the profile has no positive maximum for a pending chapter.
It is a reason to check the edition index, not to schedule a passage comparison.
Only `--fetch` makes requests or writes files. The report cannot approve mappings,
change the registry or mark chapters reviewed.

From the repository root:

```sh
python3 tools/swarm/source_gaps.py
python3 tools/swarm/source_gaps.py --profile yvp-1111-skb --list
python3 tools/swarm/source_gaps.py --indexes /path/to/indexes --list --limit 25 --offset 0
```

The default JSON summary counts affected `profiles`, `profileBooks` (edition
and book pairs), contiguous `runs` and `profileChapters`. It uses the
[review campaign](swarm-verification.md) queue, including the same review
exclusions and dispute precedence. Editions sharing a fingerprint still count
separately. `--profile` restricts the entire report to one registered edition.

`--list` adds `items` sorted by profile ID, book code and chapter. Each run
has inclusive `firstChapter` and `lastChapter`, the edition's `indexStatus`,
chapter counts in `byStatus`, and up to ten `presentExamples` with chapter and
raw maximum. A conflicting observation does not split the registry run.
Pages default to 25 runs; use `--limit` (1–100) and `--offset` (runs to skip).
Counts and validation always cover the entire selected scope, not just the page.

## Collect a snapshot

With `YVP_APP_KEY` supplied via the environment, select one profile or explicitly
select all gap editions (at most 100). Use a fresh directory under `.cache/`.
The tool checks all destinations and catalog IDs before issuing one `/index`
request per edition. It never fetches passages. If a request fails, completed
tables remain available for inspection; collection never replaces them.

```sh
python3 tools/swarm/source_gaps.py --fetch .cache/gap-sample --profile yvp-1111-skb
python3 tools/swarm/source_gaps.py --fetch .cache/gap-snapshot --all
python3 tools/swarm/source_gaps.py --indexes .cache/gap-snapshot
```

Pagination limits the displayed runs, not network requests. To replay the
original result use the same registry revision. A later revision may have
different gaps or adjusted limits even when the raw tables are identical.

## Input contract

`--indexes DIR` looks for `<profile-id>.json` only for editions with pending
source gaps in scope. Supply the **complete raw count table** returned by
`tools/yvp/index_audit.py::fetch_index` for that edition. The filename is
the edition binding; the table itself contains no ID. Do not supply a registry
profile, sparse overrides, an API envelope, a chapter sample or a pre-adjusted
table. A synthetic example:

```json
{"AAA":[6,0,0,5],"BBB":[2]}
```

Use regular UTF-8 JSON files of at most 1 MiB. A table has 1–256 distinct
three-character uppercase ASCII letter/digit book codes. Each array has
1–9,999 integer maxima in the range 0–9,999, with at least one positive
maximum per book. Position one represents chapter one. Keep zeros and original
lengths intact for fingerprinting. Duplicate keys, booleans, floats, empty
tables and malformed files fail the report without printing input or partial
results. A missing file in an existing directory is counted, not an error.

## Reading the result

`profilesByIndex` counts each affected edition once. Without a snapshot the
status is `notChecked`; without that edition's file it is `missingTable`.
For each available table, `index_audit.compare` checks the entire edition:

- `rawMatch`: the raw fingerprint equals the recorded fingerprint.
- `bridgeAdjustedMatch`: only the fingerprint after extending known terminal
  bridges to their printed ends matches the recorded fingerprint.
- `markerReceiptMatch`: the full raw digest matches a separately validated
  [editorial-marker replay](audits/yvp-tampuan-notices.md). Raw differences
  remain visible; the snapshot alone cannot establish the content of a marker.
- `changedIndex`: no applicable receipt matches. Even a change in a different
  book prevents confirmation of **every** gap in this edition.

`chaptersByStatus` counts individual edition-chapters. Unchecked or missing
tables retain the statuses above. For supplied tables:

- `noticeOnly` is a positive opening for a documented whole-chapter notice
  at the pinned raw and effective digests, not an absent index entry.
- `observedPresent` is a conflict: an unexplained positive maximum.
- `missingBook` means the entire book is absent. `missingProfileBooks` counts
  these affected edition/book pairs once, even across several runs.
- `confirmedAbsent` means a zero or a chapter past the array end **in a
  present book**. It requires a matching receipt, a reconstructed registry
  matching both the recorded fingerprint and the adjusted table, and no
  bridge or decision conflicts.
- `unconfirmedAbsent` records the same zero or missing tail when any of
  those checks fail. Investigate the full edition before considering repairs.

Confirmation applies only to index structure. It says nothing about where
content belongs or whether any two verses correspond. See the
[partial-book audit](audits/yvp-index-tails.md) for the separate evidence
required for a registry correction.

Run the synthetic tests with
`python3 -B -m unittest discover -s packages/python/tests -p test_source_gaps.py`.
