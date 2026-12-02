# French Old Testament renumbering, second batch

On 2026-12-01 two independent workers on different models compared 18 complete chapters fetched from the YouVersion Platform, using chapter pilot rubric v2. Louis Segond 1910 (`yvp-93-lsg`) and Ostervald (`yvp-131-ost`) were the sources. As in the [first batch](yvp-french-ot-renumbering.md), the anchor was the Orthodox Jewish Bible (`yvp-130-tojb2011`), an English edition whose live index uses Original numbering. Its profile has no mapping overrides, and its chapter counts equal the Original counts in every chapter compared here, so its coordinates are Original coordinates.

Thirteen chapters reached `tier_1_llm_verified` consensus on all 337 source markers, with both checks verified on every row. Each agreed alignment matches the existing profile rule and the resolver output, so these profiles did not change.

| Source edition and chapter | Alignment with Original numbering |
|---|---|
| Louis Segond, Genesis 32 | Verses 1–32 correspond to 2–33. |
| Louis Segond and Ostervald, 1 Kings 5 | Verses 1–18 correspond to 15–32. |
| Ostervald, Exodus 8 | Verses 1–4 correspond to Original 7:26–29, and 5–32 to 8:1–28. |
| Louis Segond and Ostervald, Exodus 22 | Verse 1 corresponds to Original 21:37, and 2–31 to 22:1–30. |
| Ostervald, Numbers 17 | Verses 1–13 correspond to 16–28. |
| Louis Segond, Deuteronomy 23 | Verses 1–25 correspond to 2–26. |
| Ostervald, Deuteronomy 29 | Verse 1 corresponds to Original 28:69, and 2–29 to 29:1–28. |
| Louis Segond and Ostervald, Jeremiah 9 | Verse 1 corresponds to Original 8:23, and 2–26 to 9:1–25. |
| Louis Segond and Ostervald, Daniel 6 | Verses 1–28 correspond to 2–29. |

The other five chapters divide a clause differently from the Original verse breaks. Louis Segond Numbers 17 reached full consensus and changed its profile. Four chapters went to the dispute queue for human review.

[Louis Segond 1910](https://www.bible.com/versions/93) · [Ostervald](https://www.bible.com/versions/131) · [Orthodox Jewish Bible](https://www.bible.com/versions/130)

## Louis Segond Numbers 17

Both workers agreed on every row, and every adjacent and boundary check was verified. Louis Segond begins verse 3 with the instruction to write each leader's name on his rod. In the Original numbering that instruction closes verse 17. Ostervald keeps it at the end of its verse 2, matching the Original break. eBible's `fraLSG` begins verse 3 at the same place as Platform 93.

The `NUM 17:1-13 -> NUM 17:16-28` rule in `yvp-93-lsg` became five rules, following the Nehemiah 10 pattern from the first batch:

| Louis Segond | Original | Kind |
|---|---|---|
| 17:1 | 17:16 | renumber |
| 17:2 | 17:17a | partial |
| 17:3a | 17:17b | partial |
| 17:3b | 17:18 | partial |
| 17:4–13 | 17:19–28 | parallel range |

Links continue through the English Standard numbering, so Louis Segond 17:2 resolves to English 17:2a and 17:3 to English 17:2b and 17:3.

## Disputes

Each record in `data/disputes/` keeps the runner's output and a recommended rule set under `judgeReview`. All four were resolved on 2026-12-02 with the recommended rules. See [the rulings](yvp-french-ot-dispute-rulings.md).

| Edition and chapter | What differs | Worker result |
|---|---|---|
| Ostervald, Genesis 32 | Verse 7 ends with the speech introduction (one Hebrew word) that opens Original verse 9. | Both chose whole-verse coordinates. Worker A marked the boundary ambiguous. |
| Ostervald, Deuteronomy 23 | Verse 12 runs on into the first clause of Original verse 14, and verse 13 holds the rest of 14. Louis Segond breaks where the Original does. | Both chose the same split and partial rows. Both marked the boundary ambiguous. |
| Ostervald, Leviticus 6 | Verse 29 holds only the first clause of Original 6:22. Verse 30 begins with its second clause and continues through 6:23. | Both chose the same partial and split rows. Both marked the boundary ambiguous. |
| Louis Segond, Deuteronomy 29 | Verse 22 ends partway into the list that opens Original verse 22, and verse 23 holds the rest. eBible `fraLSG` divides it the same way. Ostervald breaks where the Original does. | Worker A chose split and partial rows. Worker B chose whole-verse coordinates. |

In Genesis 32 only a speech introduction moves, and in Louis Segond Deuteronomy 29 two nouns. In Ostervald Deuteronomy 23 and Leviticus 6 a full clause moves. The recommended subverse rules follow the Numbers 17 pattern above.

On 2026-12-02 eBible's public-domain Ostervald (`fra_fob`) was compared with Platform 131 in all three Ostervald chapters. It has the same number of verses, starts every verse at the same word, and has the same word counts and closing words in the disputed verses. The divisions belong to the Ostervald text and are not Platform formatting. The two texts match word for word, so `fra_fob` is probably the same digitization, not an independent printing. Each Ostervald dispute record carries this as an `evidence_added` history entry.

## Verification evidence

The packet digest covers the witness texts, structure flag, edition IDs and rubric. Confidence ranges cover every row of the chapter. Rows that either worker scored below 90 are listed after the table.

| Edition and chapter | Packet SHA-256 | Rows | Worker A | Worker B | Decision |
|---|---|---|---|---|---|
| yvp-93-lsg · GEN 32 | `038d44885636b8a3f76f5fadf587887bce69e280d3a12d74cc6c238964ee51a7` | 32 | 97 | 93 | consensus |
| yvp-131-ost · GEN 32 | `bd2add72ccb51c472a6fe37fbc47ea0f242c0a946adcac08a3f37686f13c5014` | 32 | 88–97 | 93 | dispute, 2 rows |
| yvp-93-lsg · 1KI 5 | `725037741383e01ae69541a7fdad2ac5baac399f189c5e6dd1fc5b7498799071` | 18 | 97 | 93 | consensus |
| yvp-131-ost · 1KI 5 | `d5aa3be66b476bafac5726f24d9de584f7ff1d17db96a20f3f27b7d8ac4000bd` | 18 | 97 | 93 | consensus |
| yvp-131-ost · EXO 8 | `b52ec17c965bc4d4977502d185a763cf8796e061a140770eff763ebabe6c594b` | 32 | 95 | 95 | consensus |
| yvp-93-lsg · EXO 22 | `ac4ff3bac5d85ed9df27f6ff9ba71b449911ece2d80886615c0d262b85e039fb` | 31 | 93–97 | 93 | consensus |
| yvp-131-ost · EXO 22 | `6e370d890e9f37d9b399b3d8d0ce2c4d29e04791a87f05bc2ed8f44bced26f22` | 31 | 93–97 | 93 | consensus |
| yvp-131-ost · LEV 6 | `3548883f6ba707532cc893b4c66727b44db40cc2e4e823e8c003887420402115` | 30 | 70–95 | 72–95 | dispute, 2 rows |
| yvp-93-lsg · NUM 17 | `600ef7c920a3bb0fab9c54de543e38003ef0b2e17c9f5e50949878353dd72b69` | 13 | 78–95 | 80–95 | consensus |
| yvp-131-ost · NUM 17 | `857537cb27ed70f4ec71ad25977317d749e5c8349074bc3d27afff17db64a7d2` | 13 | 92–95 | 95 | consensus |
| yvp-93-lsg · DEU 23 | `b4f9e3d11c4a0a15541642bc6c002d0ab247064e1014ba20b072c67b8e39f6d4` | 25 | 95 | 95 | consensus |
| yvp-131-ost · DEU 23 | `58d6d528cf5ecb3b6ee938b92f060a8588d753584c4ea475caefd3c9ea7ef9fe` | 25 | 70–95 | 78–95 | dispute, 2 rows |
| yvp-93-lsg · DEU 29 | `644917d457fc19ceada9cc16c479c22cdd82eadb1b9442ab576c289c89b27ecb` | 29 | 78–95 | 95 | dispute, 2 rows |
| yvp-131-ost · DEU 29 | `b7dc99be285e7ffa42653da940e60e2be523a933bfae1d040b021458ee791dee` | 29 | 95 | 95 | consensus |
| yvp-93-lsg · JER 9 | `65db57489944795cee36d6e6a5645968bab5a9a0e1b2780fa5f2bddf290eece2` | 26 | 95 | 95 | consensus |
| yvp-131-ost · JER 9 | `66e6baa35f700adb920e5550cb7c893d6add12fe15e279f6a59b10d47e64f933` | 26 | 95 | 95 | consensus |
| yvp-93-lsg · DAN 6 | `918d86a8eaacc487a5e8a32affca2b400516a01a69cad37584424de97d8fe67f` | 28 | 95 | 95 | consensus |
| yvp-131-ost · DAN 6 | `99a0216bbe3e8e8c1ffa638cdea73e93ae28c8da4a63e55661e737fe953b4311` | 28 | 95 | 95 | consensus |

Rows below 90 (Worker A, Worker B): Ostervald Genesis 32:7 and 32:8 (88, 93 each). Ostervald Leviticus 6:29 (78, 72) and 6:30 (70, 72). Louis Segond Numbers 17:2 and 17:3 (78, 80 each). Ostervald Deuteronomy 23:12 (70, 78) and 23:13 (78, 78). Louis Segond Deuteronomy 29:22 and 29:23 (78, 95 each). Every low row falls at one of the five clause-level differences above.

The Exodus 8 and 22, Leviticus 6, Deuteronomy 29 and Jeremiah 9 windows included the preceding Original chapter. The comparison blocks were discarded after adjudication.
