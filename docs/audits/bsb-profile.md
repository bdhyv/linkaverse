# Berean Standard Bible structural profile

On 2026-12-01, the publisher’s third-printing translation table and the extracted YouVersion edition 3034 agreed on the per-chapter maxima for all 66 books and 1,189 chapters. The sorted chapter-count table has fingerprint `sha256:1ab0b0223f9218166fe2a589e4afd23350b3daf26007419f35c1303f3c1d3ffe`. Relative to the compiled English scheme, 3 John 1 ends at 14 and Revelation 12 ends at 17. [Publisher downloads](https://berean.bible/downloads.htm) · [Platform structural profile](../../registry/profiles/yvp-3034-bsb.json)

The tab-separated publisher table had SHA-256 `aa2a9a0f004d015738cd1839c7c56c3be2549e0d4f4537090c2017268c223c60`. To reproduce the check, group rows from each nonempty `VerseId` through the row before the next ID. Of 31,102 numbered groups, 16 had no nonblank entry in the `BSB version` column. These were exactly the 16 main-text omissions identified by the Platform profile. For each, the preceding verse’s footnotes identify the included variant and its verse number, so the publisher-edition profile sets `inFootnote` to true. Only structural findings are stored here. [Publisher translation table](https://www.bereanbible.com/bsb_tables.tsv)

This check establishes numbering and the placement of the reported variants. No new cross-edition alignment rules or verse bridges were derived.
