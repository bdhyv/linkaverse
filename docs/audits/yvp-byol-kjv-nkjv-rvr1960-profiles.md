# KJV (1), NKJV (114), and RVR1960 (149) structural profiles

Structural verification report for three YouVersion Bible IDs prepared for bring-your-own-license (BYOL) YouVersion Platform usage: `yvp-1-kjv` (King James Version, YouVersion ID `1`), `yvp-114-nkjv` (New King James Version, YouVersion ID `114`), and `yvp-149-rvr1960` (Biblia Reina Valera 1960, YouVersion ID `149`). None of the three appears in the public `data/yvp/catalog.json` snapshot yet, so all three are indexed directly under `registry/profiles/` and packed into the Linkaverse bundle. Zero Scripture text is stored.

All 66 Protestant books and 1,189 chapters were checked structurally for all three editions against the compiled `eng` scheme and cross-checked against [STEPBible TVTMS](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification).

## `yvp-1-kjv` (YouVersion ID 1, King James Version)

- **Canon and base scheme:** `protestant_66`, `baseScheme: "eng"`, `language: "en"`.
- **Chapter maxima (`maxVerseOverrides`):** Two chapters differ from `eng`: `3JN 1` has 14 verses and `REV 12` has 17 verses. All other 1,187 chapters match `eng`.
- **Fingerprint:** `sha256:1ab0b0223f9218166fe2a589e4afd23350b3daf26007419f35c1303f3c1d3ffe`. Matches `rvr-1909`, `yvp-12-asv`, `yvp-147-rves`, `yvp-175-kjv`, and `yvp-114-nkjv`.
- **Mapping overrides:** Subverse `partial` rules matching `kjv-1769`: `3JN 1:14a -> 3JN 1:14`, `3JN 1:14b -> 3JN 1:15`, `REV 13:1a -> REV 12:18`, and `REV 13:1b -> REV 13:1`.
- **Omissions and bridges:** None (`0` omissions, `0` bridges). All 17 NT textual-variant verses (`MAT 12:47` plus `MAT 17:21` through `ROM 16:24`) appear in the main text.
- **Confirmed `eng` parity:** `ACT 19` (41 verses), `2CO 13` (14 verses), `ROM 14:23` and `ROM 16:24-27`, all 28 major `eng` OT chapter boundaries, and all 116 Psalm superscriptions placed outside verse 1 match `eng`.
- **Registry disambiguation:** `yvp-175-kjv` (Thai KJV, language `th`, YouVersion ID `175`) shares the `KJV` abbreviation. The numeric YouVersion ID in the profile slug keeps `yvp-1-kjv` and `yvp-175-kjv` distinct.

## `yvp-114-nkjv` (YouVersion ID 114, New King James Version)

- **Canon and base scheme:** `protestant_66`, `baseScheme: "eng"`, `language: "en"`.
- **Chapter maxima (`maxVerseOverrides`):** Two chapters differ from `eng`: `3JN 1` has 14 verses and `REV 12` has 17 verses. All other 1,187 chapters match `eng`.
- **Fingerprint:** `sha256:1ab0b0223f9218166fe2a589e4afd23350b3daf26007419f35c1303f3c1d3ffe`.
- **Mapping overrides:** Same four verified `partial` rules as `yvp-1-kjv`: `3JN 1:14a -> 3JN 1:14`, `3JN 1:14b -> 3JN 1:15`, `REV 13:1a -> REV 12:18`, and `REV 13:1b -> REV 13:1`.
- **Omissions and bridges:** None (`0` omissions, `0` bridges). All 17 NT textual-variant verses appear in the main text without brackets.
- **Confirmed `eng` parity:** `ACT 19` (41 verses), `2CO 13` (14 verses), `ROM 14:23` and `ROM 16:24-27`, all 28 major `eng` OT chapter boundaries, and all 116 Psalm superscriptions placed outside verse 1 match `eng`.

## `yvp-149-rvr1960` (YouVersion ID 149, Biblia Reina Valera 1960)

- **Canon and base scheme:** `protestant_66`, `baseScheme: "eng"`, `language: "es"`.
- **Chapter maxima (`maxVerseOverrides`):** Two chapters differ from `eng`: `PSA 47` has 10 verses and `REV 12` has 17 verses. All other 1,187 chapters match `eng`. Unlike `rvr-1909` and `yvp-147-rves` (which end `3JN 1` at verse 14), RVR1960 splits `3JN 1:14` and `3JN 1:15` to match `eng`.
- **Fingerprint:** `sha256:a93d565d190f046129d1908301666e0ca48ff39d145022036844a766a6029502`. Distinct from every previously indexed YVP profile.
- **Mapping overrides:**
  - **Psalm 47 (`PSA 47 = 10`):** Even though `org` also counts 10 verses in Psalm 47 (by numbering the superscription as verse 1), RVR1960 places the superscription outside verse 1 and matches `eng` through verse 8, then splits `eng PSA 47:9` (`org PSA 47:10`) across `PSA 47:9` and `PSA 47:10`. Recorded as `PSA 47:9 -> PSA 47:9a` (`partial`) and `PSA 47:10 -> PSA 47:9b` (`partial`).
  - **Revelation 12-13 (`REV 12 = 17`):** `REV 13:1` opens with `org`/`eng` `REV 12:18` followed by `REV 13:1`. Recorded as `REV 13:1a -> REV 12:18` (`partial`) and `REV 13:1b -> REV 13:1` (`partial`).
- **Omissions and bridges:** None (`0` omissions, `0` bridges). All 17 NT textual-variant verses appear in the main text.
- **Confirmed `eng` parity:** `ACT 19` (41 verses), `2CO 13` (14 verses), `3JN 1` (15 verses), `ROM 14:23` and `ROM 16:24-27`, all 28 major `eng` OT chapter boundaries, and all Psalm superscriptions (including the 9 Hallelujah and acrostic Psalm headers that sit outside verse 1 without shifting verse 1) match `eng`.
