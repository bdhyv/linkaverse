# Louis Segond 1910

On 2026-12-01, YouVersion Bible 93 identified itself as *La Sainte Bible par Louis Segond 1910*. Every chapter maximum from its index matched the primary verse markers in eBible’s `fraLSG` USFM archive. Both sources yielded 66 books, 1,189 chapters, and no internal numbering gaps or explicit verse bridges. Archive SHA-256 is `64c4fe2a84d92f958deb0d1add4247d126a21c8a51e5b3058338f661a42d4900`. [Platform metadata](https://api.youversion.com/v1/bibles/93) · [USFM source](https://www.ebible.org/Scriptures/fraLSG_usfm.zip)

Use `tools/extract_structure.py` on the unzipped USFM files to reproduce the chapter table. Relative to `org`, 54 present chapters have a different maximum or extend the book. The profile also zeroes the inherited fourth chapter of Joel. Malachi has four chapters in this edition, including six verses in chapter 4.

The 22 explicit mapping rules come from the previously verified Platform 93 profile. Its edition-specific evidence covers selected boundaries in Genesis, Ecclesiastes, Job, Nehemiah, Malachi and Mark. Chapter-count agreement alone does not establish further verse correspondences. [Source rules at the reviewed revision](https://github.com/bdhyv/linkaverse/blob/cae49a3/registry/profiles/yvp-93-lsg.json)

On 2026-12-02 the profile took the 42 Old Testament rules it lacked from `yvp-93-lsg`, after eBible `fraLSG` and Platform 93 matched verse counts and verse starts in every chapter those rules touch. The comparison, the chapters that still lack verse-by-verse review, and the dispute ruling are in [the French OT dispute rulings](yvp-french-ot-dispute-rulings.md).
