# Five New Testament bridge chapters from the triage queue

On 2026-12-07 two independent workers compared five complete chapters from the top of the triage queue (`python3 tools/swarm/triage.py --limit 10`), using version 2 of the chapter pilot rubric. The workers were Claude Opus and Claude Sonnet, and neither saw the other's output. They covered all 204 printed source markers, verified the adjacent-verse and boundary checks for every row, and agreed on every coordinate and relation. The adjudicator returned `tier_1_llm_verified` for each chapter.

| Edition and chapter | Comparison edition | Printed bridges | Result |
|---|---|---|---|
| Fanamaket, Mark 9 | WEB, Mark 9 | 5–6, 43–44, 45–46 | 5–6 covers both anchor verses. 43–44 and 45–46 carry content only for 43 and 45. |
| Akawaio, Mark 9 | WEB, Mark 9 | 43–44, 45–46 | 43–44 and 45–46 carry content only for 43 and 45. Verses 5 and 6 are printed separately and match individually. |
| Fanamaket, Mark 15 | WEB, Mark 15 | 27–28, 42–43 | 27–28 carries content only for 27. 42–43 covers both anchor verses. |
| Fanamaket, Acts 15 | Geneva, Acts 15 | 17–18, 33–34 | 17–18 covers both anchor verses. 33–34 carries content only for 33. |
| Akawaio, Acts 24 | Geneva, Acts 24 | 6–7, 18–19 | 6–7 carries content only for 6. 18–19 covers both anchor verses. |

Every other source marker matches its anchor verse one to one, including the verse after each bridge. None of the five chapters has a one-verse offset. [Fanamaket (1427)](https://www.bible.com/versions/1427) · [Akawaio (308)](https://www.bible.com/versions/308) · [World English Bible (206)](https://www.bible.com/versions/206) · [Geneva Bible (2163)](https://www.bible.com/versions/2163)

## Bridges over critical-text verses

The five chapters print 11 bridges. Four cover both of their printed verses. The other seven carry no content for their second printed verse. In each case that verse is one absent from the critical Greek text: Mark 9:44, 9:46 and 15:28, and Acts 15:34 and 24:7. Both editions keep the number in the printed label, so the numbering stays continuous. In Acts 24 the longer text also adds words at the end of verse 6 and the start of verse 8. Both workers mapped Akawaio verse 8 one to one and treated wording differences inside verses 6 and 8 as textual variation, not a numbering difference.

The profiles are unchanged. A profile's `bridges` field records the printed unit, and `omissions` is reserved for verse numbers an edition skips, which these two editions do not. A link to WEB Mark 9:44 therefore still resolves as `merged` to the printed block 9:43–44, which is where the edition displays that number. The workers' rows for these blocks (for example 9:43–44 → 9:43, `renumbered`) were not applied as mapping overrides, because that would remove the printed second verse from the resolution.

One question stays open for policy review. It is whether a bridge over an absent variant verse should resolve as `absent_textual_variant`, with the bridge as its fallback anchor. That choice would apply to every profile with the same pattern, not only these two editions.

## Anchors

ASV, the anchor in earlier chapter reviews, prints Mark 9:44, 9:46 and 15:28 and Acts 15:34 and 24:7 as empty markers, with the text in footnotes that the fetcher removes. The chapter pilot rejects empty anchor blocks.

The Mark chapters use WEB, which has text at 9:44, 9:46 and 15:28. WEB is empty at Acts 15:34 and 24:7, so the Acts chapters use the Geneva Bible. BSB (3034) has no marker for any of the five verses.

The registry profiles for ASV, WEB and Geneva (`yvp-12-asv`, `yvp-206-engwebus`, `yvp-2163-enggnv`) all use the `eng` base. None of them has a chapter override, bridge or omission in these four chapters, so anchor coordinates are English Standard coordinates.

## Queue items not checked

Triage ranks NLT Numbers 1 and 2 (`yvp-116-nlt`, 12 printed bridges each) second and third. The Platform key returned HTTP 403 for NLT (116) and for KJV (1), so the NLT chapters could not be fetched. They stay in the queue for a key with access to that edition.

Several queue rows list more than one profile sharing the same evidence. The Mark 9 row behind Akawaio lists six, and the Mark 15 and Acts 15 rows add `yvp-4018-mxm` to Fanamaket. Only the edition named in each table row above was checked, because a review is never inherited by a cluster peer.

## Independent review evidence

Packet digests include both witnesses and the comparison rubric. Confidence is the worker's own score per source row, shown as minimum, median and maximum. The lowest scores in every chapter are on the bridges over critical-text verses.

| Edition and chapter | Packet SHA-256 | Rows | Worker A confidence | Worker B confidence |
|---|---|---:|---|---|
| yvp-1427-bjp · MRK 9 | `1b97f7a37e558178cc3eca748ba173f85caf1056b6e0975256cadc148cc3bbdb` | 47 | 90 / 95 / 95 | 72 / 92 / 92 |
| yvp-308-ake · MRK 9 | `8783e28efe276d5f031ba58cf90b627982c6b8f74712d76ca03382c807166c4d` | 48 | 88 / 93 / 93 | 70 / 92 / 92 |
| yvp-1427-bjp · MRK 15 | `e00089eed195fb21fb3ca573eb380dc2da466f75fb3bdaa0ad4236b0f0cae7c1` | 45 | 90 / 96 / 96 | 78 / 95 / 95 |
| yvp-1427-bjp · ACT 15 | `40f31778d2dafd7b40f7aba351ec5796e7e628448df5da76ef3ada5d3b2daaed` | 39 | 82 / 95 / 95 | 75 / 93 / 93 |
| yvp-308-ake · ACT 24 | `c80a373c9aece6283af18efb703c5f32fab7b5a8eeb597e58ee0e046fc7e889e` | 25 | 80 / 92 / 92 | 72 / 90 / 90 |

To reproduce a packet, fetch the pair with `tools/yvp/fetch_chapter_pair.py` (for example `--target-id 1427 --anchor-id 206 --book MRK --chapters 9`). Build the target structure from the registry profile: the `eng` chapter maxima, the profile's `bridges`, and its omission references as `skippedVerses`. Then run `tools/swarm/run_pilot.py chapter` with `--base data/compiled/schemes/eng.json`. The vectors in [`conformance/v1/yvp-triage-nt-bridges.json`](../../conformance/v1/yvp-triage-nt-bridges.json) fix the resulting resolutions, including the verse after each bridge.
