# The versification problem

Bible chapters were added in the 13th century (commonly attributed to Stephen Langton) and verse numbers in the 16th century (Robert Estienne's 1551 Greek New Testament and 1555 Vulgate, following earlier Hebrew Masoretic verse divisions). None of these numbers are part of the original texts. Because Jewish, Eastern Orthodox, Catholic, and Protestant traditions standardized their printed editions independently, a single `Book Chapter:Verse` string does not uniquely identify a passage of Scripture across translations.

## Nine classes of divergence

Any software that links, compares, indexes, or renders Bible passages across translations runs into nine distinct failure modes. Conflating them into a single flat lookup table is why most versification tools break on real Bibles.

### 1. Psalm superscriptions (verse 0 vs verse 1 or 2)

In the Hebrew Masoretic Text (`org`), Psalm headings ("A Psalm of David, when Nathan the prophet went to him...") are numbered as verse 1, or verses 1 and 2 for long headings like Psalm 51. Most English translations (`eng`) treat the superscription as unnumbered (represented as verse `0` in USFM/Copenhagen notation) and start verse 1 at the first poetic line.

- `PSA 22:31` (`eng`) = `PSA 22:32` (`org`).
- `PSA 51:0` (`eng`) covers both `PSA 51:1` and `PSA 51:2` (`org`), so `PSA 51:1-19` (`eng`) maps to `PSA 51:3-21` (`org`).
- `PSA 23` is an exception in `eng` vs `org`: both have 6 verses, because `PSA 23:1` in Hebrew combines the short superscription with the first line.

### 2. Psalm numbering shifts

The Septuagint (`lxx`), Latin Vulgate (`vul`), and Russian Synodal (`rso` and `rsc`) traditions merge Hebrew Psalms 9 and 10 into a single Psalm 9, and later merge 114 and 115 while splitting 116 and 147. Every tradition finishes with 150 Psalms, while nearly every Psalm number from 10 through 147 disagrees by one.

- `PSA 22:31` (`eng`) = `PSA 22:32` (`org`) = `PSA 21:32` (`lxx`).
- `PSA 23:1` (`eng`) = `PSA 23:1` (`org`) = `PSA 22:1` (`lxx`, `vul`, `rso`).

### 3. Chapter boundary shifts

Chapters start in different places across traditions. Once a chapter boundary moves, every verse after the split shifts until the next chapter aligns.

- **Malachi.** 4 chapters in `eng`, `vul`, `rso`, `rsc`; 3 chapters in `org` and `lxx`. `MAL 4:1-6` (`eng`) = `MAL 3:19-24` (`org`).
- **Joel.** `JOL 2:28-32` (`eng`) = `JOL 3:1-5` (`org`), and `JOL 3:1-21` (`eng`) = `JOL 4:1-21` (`org`).
- **Genesis 31/32, Exodus 8, Numbers 16/17, 1 Samuel 20/21, 1 Kings 4/5, Jonah 1/2, Daniel 3/4, Hosea 1/2, Isaiah 9, Nehemiah 3/4.** All contain chapter-boundary offsets between `org` and `eng`.

According to Tyndale House's STEPBible analysis, Hebrew verse breaks themselves differ in only 7 verses, yet chapter boundary shifts and Psalm superscriptions shift the numbering of almost 2,800 verses in the Hebrew Bible.

### 4. One-to-many splits and many-to-one merges

One verse in scheme A can correspond to two verses in scheme B, or vice versa.

- `2CO 13:12` in `org` (13 verses in chapter 13) splits into `2CO 13:12-13` in KJV-based English Bibles (14 verses), shifting `2CO 13:13` (`org`) to `2CO 13:14` (`eng`).
- `PSA 51:0` (`eng`) maps to the two-verse range `PSA 51:1-2` (`org`).

Paratext `.vrs` files cannot represent one-to-range mappings cleanly. In the Copenhagen Alliance `eng.json` file, `PSA 51:0` maps only to `PSA 51:2`, dropping `PSA 51:1`.

### 5. Sub-verse boundary shifts

A verse break moves by a clause or sentence rather than a whole verse.

- `REV 12:18` in `org` and NRSV ("And the dragon stood on the sand of the seashore") is attached to the start of `REV 13:1` (`REV 13:1a`) in KJV and some English editions.
- `3JN 1:15` in `org` and NRSV is the second half of `3JN 1:14` (`3JN 1:14b`) in KJV.
- `ROM 16:25-27` in `eng` and `org` appears at `ROM 14:24-26` in `rso` and `rsc`.

### 6. Textual-variant omissions (critical text vs Textus Receptus)

Modern translations based on the Nestle-Aland / UBS Greek New Testament omit roughly 16 verses that appear in the KJV and other Textus Receptus translations (often moving them to footnotes):

`MAT 17:21`, `MAT 18:11`, `MAT 23:14`, `MRK 7:16`, `MRK 9:44`, `MRK 9:46`, `MRK 11:26`, `MRK 15:28`, `LUK 17:36`, `LUK 23:17`, `JHN 5:4`, `ACT 8:37`, `ACT 15:34`, `ACT 24:7`, `ACT 28:29`, `ROM 16:24`.

These are not renumbering differences. The verse number is simply skipped in the target translation (`MAT 18:10` is followed directly by `MAT 18:12` in the NIV). A link resolver that treats this identically to a missing chapter or an invalid reference forces apps into a raw 404 instead of giving a contextual fallback (`MAT 18:10-12` plus an explanation).

### 7. Canon and alternate-book mappings

Deuterocanonical books and Greek additions do not just add books; they change book identifiers and chapter numbering.

- **Daniel.** `DAG` (Greek Daniel) folds Susanna (`SUS`, chapter 13) and Bel and the Dragon (`BEL`, chapter 14) into the book of Daniel, alongside the Prayer of Azariah and Song of the Three Young Men (`S3Y`) inside chapter 3.
- **Esther.** `ESG` (Greek Esther) inserts lettered additions (A through F) into or alongside `EST`.
- **Psalms.** Psalm 151 is `PSA 151` in Orthodox canons and `PS2 1` in Paratext's separate book ID scheme.
- **Jeremiah.** The Septuagint orders chapters 25 through 51 differently from the Masoretic Text and is roughly one-eighth shorter, placing the Oracles Against the Nations in the middle of the book rather than at the end.

### 8. Translation-specific verse bridges

Meaning-based translations frequently combine adjacent verses into a single numbered unit (such as `GEN 1:1-2` or `LUK 1:5-7`) when target-language grammar reorders clauses across verse boundaries. In USFM/USX this appears as a bridged verse marker (`\v 1-2`). The base scheme did not change, yet requesting `GEN 1:2` alone has to resolve to the bridged unit `GEN 1:1-2`.

### 9. Real translations are hybrids

Real published Bibles rarely match one of the seven standard schemes cleanly. STEPBible's TVTMS documents roughly 40 distinct regional and denominational patterns: a Spanish, German, French, or Slavonic translation may follow English numbering in one book, Vulgate in another, and Hebrew in a third, plus its own critical-text omissions and verse bridges.

## Why naive solutions fail

1. **Flat 1:1 dictionaries corrupt data.** They cannot express `1 -> N`, `N -> 1`, sub-verse splits (`13:1a`), or omissions with explanation.
2. **Seven schemes are too coarse.** Calling both KJV and NIV `eng` hides every critical-text omission and verse bridge. Calling every German or French Bible `org` or `eng` hides chapter-level hybrid deviations.
3. **Unvalidated upstream files fail silently.** Standard `.vrs` and JSON files contain dead source references, uneven range mappings (such as `DAG 13:1-63 -> SUS 1:63` in `vul.json`), and declared verse-count mismatches with no corresponding mapping rules (such as `2CO 13` having 14 verses in `eng.json` vs 13 in `org.json` with zero New Testament mappings).
4. **Hardcoded Bible structure breaks UI navigation.** Apps cannot assume every Bible has 66 books, that every chapter starts at verse 1, or that verse `N + 1` follows verse `N`.
