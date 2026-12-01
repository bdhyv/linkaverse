# New Revised Standard Version (1989) structural profile

Compiled from [STEPBible TVTMS](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification) (top-level NT comparison matrix lines 27–36 and blocks `$2Co.13:12-13`, `$3Jn.14:15`, and `$Rev.12:17-13.1a`, columns `NET2full/ NRSV`, `Greek+NRSV`, and `English2 (NRSV etc)`). Zero Scripture text is stored.

## Verified structural deviations from `eng`

1. **2 Corinthians 13 (`2CO 13=13`):** NRSV follows the Greek NA/SBLG (`org`) 13-verse division of 2 Corinthians 13: `NRSV 2CO 13:12` combines `eng`/`KJV` `2CO 13:12-13`, and `NRSV 2CO 13:13` corresponds to `eng`/`KJV` `2CO 13:14`.
2. **Matching `eng` / `org` NT boundaries:** `ACT 19` has 41 verses (matching `eng`), `3JN 1` has 15 verses (matching `eng` and `org`), and `REV 12` has 18 verses (matching `eng` and `org`).
3. **Critical-text NT omissions:** All 16 standard NA/UBS critical-text verses (`MAT 17:21` through `ROM 16:24`) are omitted from the main text and carried in footnotes (`inFootnote: true`).

## Scope note

This profile models the 66-book Protestant canon (`protestant_66`). Deuterocanonical/Apocryphal NRSV editions (`NRSVA` / `NRSVCE`) have distinct `SIR`, `TOB`, `JDT`, and `4MA` chapter tables documented separately in TVTMS and should be modeled as their own profile ID (e.g., `nrsv-1989-apocrypha`).
