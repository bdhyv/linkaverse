# Source gaps and revised editions (2026-12-24)

At `8c34865` the registry had 8,549 zero-maximum assignments across 68
editions. Reading one complete Platform `/v1/bibles/{id}/index` per edition
plus CPDV (69 total) found 7,416 consistent absences, 872 absent positions
on changed receipts, and 261 positive openings. The three
[previously held editions](yvp-index-tails.md#follow-up-editions) are now accounted
for. All changes are `tier_0_mechanical` structure or explicit abstentions;
none of these comparisons establishes translated equivalence.

Replaying the same 69 snapshots after correction gives 36 raw matches,
32 matches after terminal bridge adjustment and one Tampuan marker receipt.
The 9,070 zero-maximum assignments form 1,580 runs across 360 edition/book
pairs: 8,625 absent from the index and 445 with only an editorial notice.
Across the ten changed profiles, 119,325 checks of missing chapters against
the base and within the edition returned no targets. The Tampuan regression
test separately checks 24,138 cross-edition resolutions in both directions.

## Edition-specific evidence

- **42 CPDV:** the original stored digest is reproduced exactly by removing
  inherited `SIR 52` (13 positions). The compiled Vulgate has `ESG`, not
  `EST`. Keep the two-way book-level `EST` guard: the downward path from
  `eng` through `org` and `vul` can still carry that identifier. There is
  no cross-book correspondence implied. Parent-only guards, chapters and
  verse ranges still require actual parent coordinates.
- **2545 Brao:** metadata and index agree on identity and all 30 books.
  Removing the seven additions from the new table reproduces the prior
  recorded fingerprint. `PSA` ends at chapter 110, not 150 (607 positions
  removed). Check all 57 new chapters (1,591 positions) across `JHN`,
  `GAL`, `1JN`, `2JN`, `3JN`, `JUD`, `REV`. Of 82 inspected chapters,
  eight have interior printed ranges: `GEN 37:18-19`, `GEN 38:18-19`,
  `MAT 2:9-10`, `MRK 6:17-18`, `LUK 1:1-2`, `ROM 9:11-12`,
  `2CO 1:15-16`, `1TI 5:9-10`. Each matches the skipped index openings.
  The existing `2CO` and `JON` decisions remain unchanged.
- **2718 Tampuan:** see [numeric notice replay](yvp-tampuan-notices.md).
  Only the book lists and counts of 2545 and 2718 were refreshed from
  `/v1/bibles/{id}` in the catalog. The date of the full catalog fetch is
  unchanged.

## Seven hidden partial-book tails

The live raw digest of each edition below matches its archived fingerprint
at the indicated revision. Its *current* pre-repair digest also matched its
own overlay, which is why the offline discrepancies alone missed these cases.
After restoring the ends of 16 terminal bridges checked independently at
`/v1/bibles/{id}/passages/{BOOK}.{CH}?format=html`, the only differences
were 296 inherited chapters across 24 book tails (6,943 positions).
All chapter overrides are zero for the listed tails. Three additional
interior bridges were observed in the same marker checks.

Use the [source gap report](../source-gaps.md) with complete count tables
and the [index audit](yvp-index-reconciliation.md) for the raw and adjusted
digests. Never replace a profile with a newly extracted draft.

- `yvp-1355-wbp` (8836ddb): JDG 17-21, NUM 28-36, PSA 24-150. Terminal: 1CO 5:12-13, GEN 36:40-43, LUK 23:53-56, ROM 16:25-27. Additional bridges: 1CO 5:3-4, 1CO 5:9-11.
- `yvp-1410-xlapb` (8836ddb): EXO 35-40. Terminal: 1CO 5:12-13, ACT 8:39-40, GEN 36:40-43.
- `yvp-2018-krx` (ce1ac6f): EXO 35-40. Terminal: GEN 36:40-43.
- `yvp-353-emp` (8836ddb): 2CH 6-36, 2SA 13-24, EZR 7-10, JDG 17-21, LEV 25-27, NEH 7-13, NUM 33-36. Terminal: 1CO 5:12-13, GEN 36:40-43.
- `yvp-683-xavbp` (8836ddb): PSA 141-150. Terminal: GEN 36:40-43.
- `yvp-720-hubdbl` (8836ddb): 2SA 24, DAN 10-12, JDG 17-21, LEV 24-27, NUM 28-36, ZEC 10-14. Terminal: 1CO 5:12-13, 2CO 13:13-14, GEN 36:9-43.
- `yvp-867-tbg` (8836ddb): DAN 7-12, ISA 56-66, JDG 17-21, JOS 9-24, NUM 35-36. Terminal: 1CO 5:12-13, GEN 36:40-43. Additional bridges: 1CO 5:3-4.
