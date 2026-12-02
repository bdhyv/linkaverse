# French Old Testament dispute rulings

On 2026-12-02 the repository owner handed the rulings on five open disputes to the agent (Claude Opus 5.5) and asked it to test them with adversarial review. This page records the evidence, the rulings, and their limits. Anyone with stronger evidence can challenge a ruling by appending a `challenged` event to the dispute's history (see [DISPUTES.md](../DISPUTES.md)).

| Dispute | Ruling |
|---|---|
| [`yvp-131-ost/DEU-23`](../../data/disputes/yvp-131-ost/DEU-23.json) | Split Ostervald 23:12–13 with subverse rules |
| [`yvp-131-ost/LEV-6`](../../data/disputes/yvp-131-ost/LEV-6.json) | Split Ostervald 6:29–30 with subverse rules |
| [`yvp-93-lsg/DEU-29`](../../data/disputes/yvp-93-lsg/DEU-29.json) | Split Louis Segond 29:22–23 with subverse rules |
| [`yvp-131-ost/GEN-32`](../../data/disputes/yvp-131-ost/GEN-32.json) | Split Ostervald 32:7–8 with subverse rules |
| [`cross-edition/lsg-1910-ot-sync`](../../data/disputes/cross-edition/lsg-1910-ot-sync.json) | Copy the 42 missing Old Testament rules from `yvp-93-lsg` into `lsg-1910` |

## Method

Each disputed chapter was read in six witnesses:

- the edition's Platform text and its eBible copy (`fra_fob` for Ostervald, `fraLSG` for Louis Segond);
- the Westminster Leningrad Codex (eBible `hboWLC`), the Hebrew text that defines the Original numbering;
- the Orthodox Jewish Bible (Platform 130), an English edition with Original numbering;
- the American Standard Version (Platform 12), with English numbering;
- the other French edition.

Four fact-checkers, one per chapter, were told the proposed rules came from a careless author and that only real, cited errors counted. Each read the Hebrew and reported where every verse in the window starts and ends. A policy reviewer then argued against each tentative ruling, including a first draft that kept Genesis 32 whole, and compared both rule sets in the resolver. A third reviewer argued against the `lsg-1910` sync. Verse text stayed in the ignored `.cache/` folder and was deleted after review.

## What moves

In every chapter both copies of the edition agree, and every other witness keeps the material where the Hebrew has it. The division belongs to the edition, not to Platform formatting.

| Edition and chapter | What crosses the verse boundary | Hebrew words | Fact-check confidence |
|---|---|---:|---:|
| Ostervald, Deuteronomy 23 | Ostervald 23:12 runs on into the first clause of Original 23:14, the instruction to carry a peg, which ends at the atnach. Ostervald 23:13 refers back to it. | 4 | 97 |
| Ostervald, Leviticus 6 | Ostervald 6:29 stops before the closing clause of Original 6:22, which declares the offering most holy. Ostervald 6:30 opens with that clause. | 3 | 95 |
| Louis Segond, Deuteronomy 29 | Louis Segond 29:22 ends with the first two words of Original 29:22, two nouns naming what covers the land. | 2 | 93 |
| Ostervald, Genesis 32 | Ostervald 32:7 ends with the single word that introduces the speech in Original 32:9. | 1 | 95 |

No fact-checker found an error in the proposed subverse rules. Each said those rules describe the text more exactly than the whole-verse shift.

## Rule applied

An edition-level move gets subverse rules whatever its size. Nehemiah 10 set this precedent: its dispute rejected the whole-verse alternative once a second Louis Segond witness showed the division belonged to the edition, and only one name had moved there.

Genesis 32 tested the rule. The first draft kept its whole-verse shift because only a speech introduction moves, and the policy reviewer upheld that draft at confidence 65. It also showed the draft's cost. The whole-verse rule reports English 32:8 and Ostervald 32:8 as `exact`, but they differ by that word. [`spec/link-format.md`](../../spec/link-format.md) tells readers to open `exact` targets as equivalents. For `partial` targets it tells them to show a wider selection when they can only highlight whole verses, and to keep the precise result. A split keeps the data accurate and leaves the display choice to the reader. An exception for speech introductions would also be a new rule written nowhere else, and the reviewer showed its edges were unclear. A named speaker, for example, carries content. So Genesis 32 is split too, and the dispute record keeps the reviewer's view as its dissent.

The open CPDV and Vulgate Psalm 115 and 147 disputes ask whether an acclamation moved or was added. These rulings do not decide them.

## Rulings

The whole-verse rules were replaced:

| Profile | Source | Original | Kind |
|---|---|---|---|
| `yvp-131-ost` | DEU 23:1–11 | DEU 23:2–12 | parallel range |
| | DEU 23:12a | DEU 23:13 | partial |
| | DEU 23:12b | DEU 23:14a | partial |
| | DEU 23:13 | DEU 23:14b | partial |
| | DEU 23:14–25 | DEU 23:15–26 | parallel range |
| `yvp-131-ost` | LEV 6:8–28 | LEV 6:1–21 | parallel range |
| | LEV 6:29 | LEV 6:22a | partial |
| | LEV 6:30a | LEV 6:22b | partial |
| | LEV 6:30b | LEV 6:23 | partial |
| `yvp-131-ost` | GEN 32:1–6 | GEN 32:2–7 | parallel range |
| | GEN 32:7a | GEN 32:8 | partial |
| | GEN 32:7b | GEN 32:9a | partial |
| | GEN 32:8 | GEN 32:9b | partial |
| | GEN 32:9–32 | GEN 32:10–33 | parallel range |
| `yvp-93-lsg` | DEU 29:2–21 | DEU 29:1–20 | parallel range |
| | DEU 29:22a | DEU 29:21 | partial |
| | DEU 29:22b | DEU 29:22a | partial |
| | DEU 29:23 | DEU 29:22b | partial |
| | DEU 29:24–29 | DEU 29:23–28 | parallel range |

`LEV 6:1-7 -> LEV 5:20-26` and `DEU 29:1 -> DEU 28:69` are unchanged, and their notes now record the review. The partial rows are labeled `dispute_resolved`, and the ranges `tier_1_llm_verified`.

## `lsg-1910` sync

Before the sync, `lsg-1910` mapped 34 French chapters as if they had Original numbering. It sent Louis Segond NUM 16:40 to Original NUM 16:40, a verse that does not exist because Original Numbers 16 has 35 verses. It sent 1CH 6:1 to English 1CH 6:16 and ZEC 2:1 to English ZEC 1:18. The profile declared the French chapter counts but mapped the verses as identities, so its own data contradicted itself.

In every chapter the 42 rules touch, eBible `fraLSG` and Platform 93 have the same verse counts and start all 1,015 verses at the same first three words. The only differences at verse ends are eBible's cross-reference markers and page footers. A text that divides its verses the same way inherits the same mappings, so the rules were copied in `yvp-93-lsg` order. Each note keeps the source note and adds the comparison. Deuteronomy 29 copies the split above. After the sync, `lsg-1910` and `yvp-93-lsg` return the same status and targets for all 8,160 lookups from every verse of the 34 chapters to Original and to English.

This overrides the [profile audit](lsg-1910-profile.md)'s rule that chapter counts alone are not evidence. The same-start check is stronger than a count, but it is not a verse-by-verse reading. These chapters have had no dual-worker review in `yvp-93-lsg`: 1CH 6, 1KI 4, 2CH 2, 2KI 11–12, 2SA 18, DAN 5, DEU 12–13, DEU 22, HOS 13–14, NEH 4, NUM 16, NUM 26, and ZEC 1–2. Any clause-level shift found there later, like Nehemiah 10, has to be fixed in both profiles.

## Limits

- These are agent rulings, not a scholar's. [`spec/dispute-policy.json`](../../spec/dispute-policy.json) marks all three classes `human_required`. The owner waived that for these five disputes.
- Every reviewer was a Claude model, so the review does not meet the policy's distinct-model-family bar.
- The eBible copies are probably the same digitizations as the Platform texts, not separate printings.

## Verification

[`conformance/v1/yvp-french-ot-dispute-rulings.json`](../../conformance/v1/yvp-french-ot-dispute-rulings.json) holds 27 vectors for the four chapters. They cover each edition verse to Original and to English, and back. [`conformance/v1/lsg-1910.json`](../../conformance/v1/lsg-1910.json) adds 21 vectors for the sync. `check_invariants.py` reports no failures for `yvp-131-ost`, `yvp-93-lsg`, and `lsg-1910`.
