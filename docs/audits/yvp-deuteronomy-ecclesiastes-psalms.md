# Five full-chapter comparisons

On 2026-12-01 two independent reviewers compared complete, live YouVersion Platform chapters using version 2 of the chapter pilot rubric. They agreed on all 46 printed source markers, verified the adjacent-verse and boundary checks for every row, and covered every numbered anchor verse in order. The adjudicator returned `tier_1_llm_verified` for each chapter.

| Source | Comparison edition | Result |
|---|---|---|
| Het Boek, Deuteronomy 34 | ASV, Deuteronomy 34 | Source markers 1–10 match individually. Printed 11–12 covers both final anchor verses. |
| Japanese Living Bible, Deuteronomy 34 | ASV, Deuteronomy 34 | Source markers 1–10 match individually. Printed 11–12 covers both final anchor verses. |
| Japanese Living Bible, Ecclesiastes 1 | ASV, Ecclesiastes 1 | The six printed markers cover 1, 2, 3–7, 8–11, 12–15 and 16–18. |
| Catholic Public Domain Version, Psalm 15 | Vulgata latina, Psalm 15 | Verses 1–9 match individually. Source 10 and 11 cover, in order, the first and second parts of Latin 10. |
| Catholic Public Domain Version, Psalm 92 | Vulgata latina, Psalm 92 | Source 1, 2 and 3 divide Latin 1 into three successive parts. Source 4–7 match Latin 2–5 individually. |

The full-chapter comparisons confirm the printed bridges from the [terminal marker sweep](yvp-htb-jcb-bridge-sweep.md). ASV uses English Standard coordinates in these chapters, and Original agrees at the Dutch Deuteronomy boundary. Both Psalm witnesses use Vulgate numbering. The Latin profile has no chapter override or mapping override at either Psalm. The lowercase suffixes in the new CPDV rules identify the verified divisions within a single Latin marker.

[Het Boek (75)](https://www.bible.com/versions/75) · [Japanese Living Bible (83)](https://www.bible.com/versions/83) · [American Standard Version (12)](https://www.bible.com/versions/12) · [Catholic Public Domain Version (42)](https://www.bible.com/versions/42) · [Vulgata latina (823)](https://www.bible.com/versions/823)

## Links through Original numbering

The compiled Vulgate scheme maps Psalm 92:1 to Original Psalm 93:1. A link from CPDV Psalm 92:2 therefore goes through Latin 92:1b and lands at Original 93:1b. In the other direction, Original 93:1b–1c selects CPDV 92:2–3. The resolver carries a part label through reciprocal whole-verse renumberings and uses the recorded part labels when expanding a range. [Compiled Vulgate scheme](../../data/compiled/schemes/vul.json) · [Cross-scheme regression cases](../../conformance/v1/multihop-verse-parts.json)

## Independent review evidence

Packet digests include the witnesses and comparison rubric. Each score sequence follows printed source-marker order.

| Edition and chapter | Packet SHA-256 | Worker A confidence | Worker B confidence |
|---|---|---|---|
| yvp-75-htb · DEU 34 | `7b51b1c777427937c827e3c279861baec0daf867f2bf4d3ab8146e6940007dab` | 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99 | 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99 |
| yvp-83-jcb · DEU 34 | `bf26373dc417d8c3f45be228380ef880119d09c35557fff6f0ee2cbe2fac51bc` | 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99 | 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99 |
| yvp-83-jcb · ECC 1 | `ff3a55326b154b4af3cfa77e7d9160fc6800966b75f3d650a836cff9d01f2358` | 99, 99, 99, 99, 99, 99 | 99, 99, 99, 99, 99, 99 |
| yvp-42-cpdv · PSA 15 | `6cf74caa1ea06135e5bd4f76882dc1131be204299408e9ad5c654ce005691e41` | 99, 99, 99, 99, 99, 99, 99, 99, 99, 100, 100 | 100, 100, 100, 100, 100, 100, 100, 100, 100, 100, 100 |
| yvp-42-cpdv · PSA 92 | `389c6aa9317612cd69d8a7ba1ca35b19bc56aec3ad225fa363d97017e8c4b46f` | 100, 100, 100, 99, 100, 100, 100 | 100, 100, 100, 99, 100, 100, 100 |
