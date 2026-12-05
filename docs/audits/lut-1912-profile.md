# Lutherbibel 1912

The profile follows Toledot’s 66-book Zefania XML, revision 2 dated 2022-02-27. On 2026-12-01 the uncompressed XML had SHA-256 `c2d21598977c566b6f05a72a8c8689ee50dab92371d7db15279abf7531758ce1`. For each numbered `BIBLEBOOK` and `CHAPTER`, take the largest integer `VERS/@vnumber`. All 1,189 chapters have consecutive verse markers. Four chapter maxima differ from Original. [Edition download](https://www.toledot.info/download/bibel/SF_2022-02-27_GER_LUTH1912_xml.php) · [Profile](../../registry/profiles/lut-1912.json)

| Chapter | Toledot | Original | Evidence for mapping |
| --- | ---: | ---: | --- |
| Numbers 25 | 18 | 19 | The opening of Toledot 26:1 includes the material TVTMS assigns to Original 25:19 and 26:1. |
| 2 Kings 15 | 39 | 38 | The count is verified. The profile explicitly abstains (`unmapped` with `unverified_structural_delta`) until the exact verse correspondence is verified. |
| Nehemiah 7 | 73 | 72 | The edition distinguishes the lists at verses 68 and 69. TVTMS and the compiled English scheme map 69–73 to Original 68–72; `NEH 7:68` (absent in BHS `org`) explicitly abstains on the source side. |
| Psalm 13 | 7 | 6 | Verse 1 contains the title. Verses 6 and 7 map to Original 6a and 6b under the TVTMS Luther diagnostic. |

The Psalm 13 diagnostic specifies seven verses, no verse 30 in Psalm 9, a shorter verse 2 than verse 3, and no text before verse 1 in Psalm 13. The XML meets all four conditions. The separate German diagnostics for Psalms 54, 64 and 127 require chapter maxima of 8, 12 and 6. The edition has 9, 11 and 5. The explicit profile mappings use the applicable TVTMS rows at tier 3. [STEPBible TVTMS, CC BY](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification) · [English scheme](../../data/compiled/schemes/eng.json)

YouVersion Bible 51 and the eBible `deu1912` USFM have identical chapter maxima across all 66 books. They end Psalm 13 at verse 6 and follow a different numbering table from Toledot. Use the separate Platform profile for those coordinates. [Platform profile](../../registry/profiles/yvp-51-delut.json) · [eBible edition](https://ebible.org/bible/details.php?id=deu1912)
