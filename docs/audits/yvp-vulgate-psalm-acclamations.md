# Opening acclamations in CPDV and Vulgata latina

On 2026-12-01 two workers independently compared 29 numbered markers across three edition chapters with the American Standard Version (Platform 12). They agreed on all 29 verse destinations. For the first marker in each chapter, one worker classified the match as a renumbering and the other as partial. The chapter runner requires agreement on both fields. The three dispute records preserve the original outcomes with a null confidence tier. [CPDV (42)](https://www.bible.com/versions/42) · [Vulgata latina (823)](https://www.bible.com/versions/823) · [ASV (12)](https://www.bible.com/versions/12)

| Edition and source | Agreed ASV destinations | Result of lexical review | Pilot record |
| --- | --- | --- | --- |
| CPDV 115:1–10 | 116:10–19 | Partial at source 1 and 10. Verses 2–9 correspond in full. | [CPDV Psalm 115](../../data/disputes/yvp-42-cpdv/PSA-115.json) |
| Vulgata latina 115:1–10 | 116:10–19 | Partial at source 1 and 10. Verses 2–9 correspond in full. | [Vulgata latina Psalm 115](../../data/disputes/yvp-823-vulg/PSA-115.json) |
| CPDV 147:1–9 | 147:12–20 | Partial at source 1. Verses 2–9 correspond in full, including the closing acclamation at 9. | [CPDV Psalm 147](../../data/disputes/yvp-42-cpdv/PSA-147.json) |

STEPBible TVTMS independently gives both ranges in its Latin and English columns. A third reviewer checked the edition and ASV passages against the MACULA Hebrew WLC annotations at revision `47db250bd55d0d8577f2a94fba114ef16c35b23c`. The lexical review supports the following distinctions. [TVTMS](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification)

* **Psalm 115.** Both editions prefix their first marker with an acclamation. Hebrew 116:10 begins directly with the body of the corresponding verse (word ID `o191160100011`, Strong 0539). Hebrew 116:19 ends with a two-word acclamation (IDs `o191160190061` and `o191160190071`, Strong 1984a and 3050). ASV includes the closing acclamation. Both source editions end 115:10 before it. [MACULA Hebrew Psalm 116](https://github.com/Clear-Bible/macula-hebrew/blob/47db250bd55d0d8577f2a94fba114ef16c35b23c/WLC/lowfat/19-Psa-116-lowfat.xml)
* **Psalm 147.** CPDV prefixes its first marker with an acclamation. Hebrew 147:12 has two locally addressed singular imperatives (IDs `o191470120011` and `o191470120051`). The repeated two-word formula appears at Hebrew 147:1 and 147:20. CPDV 147:9 and ASV 147:20 both include the closing acclamation. [MACULA Hebrew Psalm 147](https://github.com/Clear-Bible/macula-hebrew/blob/47db250bd55d0d8577f2a94fba114ef16c35b23c/WLC/lowfat/19-Psa-147-lowfat.xml)

The judge recommended `partial` for each disputed opening. The remaining question is whether an edition-specific source identifies the origin of each opening acclamation. Repetition of the formula cannot identify a particular occurrence. The records keep that question available for scholarly review. The verse destinations above are suitable for reference lookup. The chapter-level pilot results were withheld from automatic application to the profiles.
