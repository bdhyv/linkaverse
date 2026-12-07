# ESV (59) and NLT (116) structural profiles

Structural verification report for two YouVersion Bible IDs prepared for bring-your-own-license (BYOL) YouVersion Platform usage: `yvp-59-esv` (English Standard Version 2025, YouVersion ID `59`) and `yvp-116-nlt` (New Living Translation, YouVersion ID `116`). Neither edition appears in the public `data/yvp/catalog.json` snapshot yet, so both are indexed directly under `registry/profiles/` and packed into the Linkaverse bundle. Zero Scripture text is stored.

All 66 Protestant books and 1,189 chapters were checked structurally for both editions against the compiled `eng` scheme and cross-checked against [STEPBible TVTMS](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification).

## `yvp-59-esv` (YouVersion ID 59, English Standard Version 2025)

- **Canon and base scheme:** `protestant_66`, `baseScheme: "eng"`.
- **Chapter maxima (`maxVerseOverrides`):** One chapter differs from `eng`: `REV 12` has 17 verses (`maxVerseOverrides: {"REV": {"12": 17}}`). All other 1,188 chapters match `eng`.
- **Fingerprint:** `sha256:81603053bb33d962064daf937bec54aa8af3d0465335e22fc2655dd3189780dc`. Matches `esv-2016`, `yvp-111-niv11`, and `yvp-100-nasb1995` on chapter counts while diverging from NIV11 and NASB at the verse boundary between Revelation 12 and 13.
- **Mapping overrides:** `REV 12:17 -> REV 12:17-18` (`merge`). ESV 2025 appends `org`/`eng` Revelation 12:18 to the end of Revelation 12:17 and keeps Revelation 13:1 aligned with `org`/`eng` Revelation 13:1, matching `esv-2016` and STEPBible TVTMS (`English3 ESV`).
- **Omissions (17):** All 16 standard NA/UBS critical-text omissions (`MAT 17:21` through `ROM 16:24`) plus `MAT 12:47`, which ESV omits from the main text and places in a footnote (`inFootnote: true`). The full-Bible scan also uncovered this missing `MAT 12:47` entry in `esv-2016`, which was updated in the same change.
- **Bridges (0):** None across all 1,189 chapters.
- **Confirmed `eng` parity:** `ACT 19` (41 verses), `2CO 13` (14 verses), `3JN 1` (15 verses), `ROM 14:23` and `ROM 16:25-27`, all 28 major `eng` OT chapter boundaries, and all 116 Psalm superscriptions placed outside verse 1 match `eng`.

## `yvp-116-nlt` (YouVersion ID 116, New Living Translation)

- **Canon and base scheme:** `protestant_66`, `baseScheme: "eng"`.
- **Chapter maxima (`maxVerseOverrides`):** None (`{}`). All 1,189 chapters match `eng`, including `REV 12` with 18 verses.
- **Fingerprint:** `sha256:9163486d3a6aa558ce69d07e5b389df7360cb7d7cdcd818924bf0a4bbb538e4c` (exact `eng` 66-book fingerprint).
- **Mapping overrides (0):** None. `REV 12:18` holds the closing verse of Revelation 12 and `REV 13:1` opens chapter 13, matching `org`, `eng`, and `nrsv-1989`.
- **Omissions (16):** All 16 standard NA/UBS critical-text omissions (`MAT 17:21` through `ROM 16:24`), each carried in a footnote (`inFootnote: true`). Unlike ESV, NLT keeps `MAT 12:47` in the main text.
- **Bridges (24):** 24 printed two-verse census bridges in Numbers 1 and Numbers 2:
  - `NUM 1`: `20-21`, `22-23`, `24-25`, `26-27`, `28-29`, `30-31`, `32-33`, `34-35`, `36-37`, `38-39`, `40-41`, `42-43` (12 bridges)
  - `NUM 2`: `3-4`, `5-6`, `7-8`, `10-11`, `12-13`, `14-15`, `18-19`, `20-21`, `22-23`, `25-26`, `27-28`, `29-30` (12 bridges)
- **Confirmed `eng` parity:** `ACT 19` (41 verses), `2CO 13` (14 verses), `3JN 1` (15 verses), `ROM 14:23` and `ROM 16:25-27`, all 28 major `eng` OT chapter boundaries, and all 116 Psalm superscriptions match `eng`.
- **Registry disambiguation:** `yvp-2652-nlt` (New Luo Translation 2020, language `luo`, YouVersion ID `2652`) shares the `NLT` abbreviation. The numeric YouVersion ID in the profile slug keeps `yvp-116-nlt` and `yvp-2652-nlt` distinct.
