# French Old Testament renumbering: 2 Samuel 19, Nehemiah 10 and Daniel 4

On 2026-12-01 two independent workers on different models compared six complete chapters fetched from the YouVersion Platform. Louis Segond 1910 (`yvp-93-lsg`) and Ostervald (`yvp-131-ost`) were the sources. The anchor was the Orthodox Jewish Bible (`yvp-130-tojb2011`). It is an English edition whose live index uses the Original numbering, and its profile has no overrides, so its coordinates are Original coordinates. Both workers used chapter pilot rubric v2.

Five chapters reached `tier_1_llm_verified` consensus on all 199 source markers, with both checks verified on every row. In each one the agreed alignment matches the existing profile rule and the resolver output exactly. Those profiles did not change. Louis Segond Nehemiah 10 went to the dispute queue and was resolved the same day with two more witnesses, which changed its rule in two profiles.

| Source edition and chapter | Alignment with Original numbering |
|---|---|
| Louis Segond and Ostervald, 2 Samuel 19 | Verses 1–43 correspond to 2–44 one for one. Original 19:1 is the closing verse of the French chapter 18. |
| Ostervald, Nehemiah 10 | Verses 1–39 correspond to 2–40 one for one. Original 10:1 is the closing verse of the French chapter 9. |
| Louis Segond and Ostervald, Daniel 4 | Verses 1–3 correspond to Original 3:31–33. Verses 4–37 correspond to 4:1–34. |

[Louis Segond 1910](https://www.bible.com/versions/93) · [Ostervald](https://www.bible.com/versions/131) · [Orthodox Jewish Bible](https://www.bible.com/versions/130)

## Louis Segond Nehemiah 10

Both workers chose the same coordinates for every row. From verse 3 onward, Louis Segond verse n corresponds to Original n+1. The first two verses divide the list of signatories at a different place. Original verse 2 ends with the second signatory. Louis Segond ends verse 1 before that name and begins verse 2 with it. Ostervald keeps the name in verse 1, which is why its chapter shifts cleanly.

Both workers proposed that Louis Segond 10:1 covers part of Original 10:2 and that 10:2 covers the rest of Original 10:2 plus Original 10:3. Worker B marked the boundary check ambiguous on both rows, so the runner recorded a dispute.

The review compared the position of the second signatory in five witnesses. Platform 93 and eBible's `fraLSG` (the archive the [Louis Segond profile audit](lsg-1910-profile.md) used) both begin verse 2 with that name. In Ostervald, the Orthodox Jewish Bible and the American Standard Version, it closes the first verse of the list. That verse is Original 10:2 and English 10:1. The two Louis Segond witnesses agree, so the division belongs to the edition and is not a Platform formatting artifact. The dispute record is now `resolved`.

The `NEH 10:1-39 -> NEH 10:2-40` rule in `yvp-93-lsg` and `lsg-1910` became four rules, following the Ostervald 1 Corinthians 3 pattern:

| Louis Segond | Original | Kind |
|---|---|---|
| 10:1 | 10:2a | partial |
| 10:2a | 10:2b | partial |
| 10:2b | 10:3 | partial |
| 10:3–39 | 10:4–40 | parallel range |

### Resolver fix

No earlier profile mapped a lettered part into a chapter that the next scheme renumbers. With these rules in place, the resolver returned Original `NEH 10:2a` unchanged when it continued to English, where it should become 10:1a. All four runtimes (Python, TypeScript, browser, and Rust) now carry a part label across reciprocal whole-verse renumberings (`renumber` / `renumbered`) and resolve multi-hop part ranges at the translated coordinate. Louis Segond 10:1 resolves to English 10:1a, and 10:2 to English 10:1b and 10:2. Labels that meet a split, merged, or non-reciprocal verse pass through unchanged so subverse parts never collide across a merge. Unit tests and conformance vectors (`conformance/v1/yvp-french-ot-renumbering.json` and `conformance/v1/multihop-verse-parts.json`) cover all four runtimes.

## Verification evidence

The packet digest covers the witness texts, structure flag, edition IDs and rubric. Worker A gave confidence 95 and Worker B gave 96 on every row of the five consensus chapters. These flat scores record each worker's overall certainty and show no per-row variation. In the disputed chapter the scores were 85 and 80 (Worker A) and 72 and 70 (Worker B) on verses 1 and 2. Every other row scored 95 and 96.

| Edition and chapter | Packet SHA-256 | Decision |
|---|---|---|
| yvp-93-lsg · 2SA 19 | 696c4c94cc2fef1fcecbc978b4df162b8affbce80388989a4ce3b0822089adb6 | consensus, 43 rows |
| yvp-93-lsg · NEH 10 | 84ae2d9a38e05c4552f578a9bfa9902aaa407e78f8b464b199d42913131dabf5 | dispute on 2 rows, resolved on review |
| yvp-93-lsg · DAN 4 | 493da6c30166ef635183ea3f0a2b32e29fc46698fe0ce0ff0f4f91bfb3c29ce5 | consensus, 37 rows |
| yvp-131-ost · 2SA 19 | f968c6fe05666e83383f649d77aadfbd09b13bbef34dfcd95b968e6f2bb7251e | consensus, 43 rows |
| yvp-131-ost · NEH 10 | 484fabed2b81c5da08d6847e609008e5b0eafe63edcf91b6beecbc83cc44d65e | consensus, 39 rows |
| yvp-131-ost · DAN 4 | c9c0c3d58e1db61d38c62e5a934545774109282cf10e756117c85b95de671e6a | consensus, 37 rows |

The Daniel windows included Original chapters 3 and 4. The comparison blocks were discarded after adjudication.
