# Russian Synodal 1876

The profile covers the 66-book Russian Synodal digital edition that eBible distributes as `russyn` (module `russyn1876eb`). Its USFM archive had SHA-256 `9af20fe73fff9370acc8fd03cc0ffa718e1cf107d83fc401d41dcadc6c4e4a88` on 2026-12-01. The registry uses the canonical Russian Synodal scheme `rsc` for this book set. The larger Orthodox book set has its own scheme, `rso`. [Edition metadata](https://ebible.org/bible/details.php?id=russyn) · [USFM source](https://www.ebible.org/Scriptures/russyn_usfm.zip)

Running `tools/extract_structure.py` on the 66 USFM files produced the same 1,189 chapters as `rsc`. Three last-verse markers differ from the compiled base. Joshua 24 ends at 36, Proverbs 4 at 29 and Proverbs 13 at 26. The extractor found no internal numbering gaps or explicit verse bridges. These counts alone establish no additional alignments.

The compiled scheme provides the mappings for the Romans doxology (`ROM 14:24-26` in the edition) and the Psalm 22/23 numbering shift. Conformance cases exercise the Romans range in both directions and Psalm 22:1 from the edition into Original. [Compiled scheme](../../data/compiled/schemes/rsc.json)
