# English Standard Version (2016) structural profile

Compiled from [STEPBible TVTMS](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification) (top-level NT comparison matrix lines 27–36 and block `$Rev.12:17-13.1a`, column `English3 (ESV etc)`). Zero Scripture text is stored.

## Verified structural deviations from `eng`

1. **Revelation 12:17–13:1 boundary (`REV 12=17`):** Unlike KJV, NIV, and NASB (which attach `org`/`NRSV` `REV 12:18` to the start of `REV 13:1`), ESV keeps `REV 13:1` aligned with `org`/`NRSV` `REV 13:1` and appends the `REV 12:18` clause to the end of `REV 12:17`. The profile records `REV 12:17 -> REV 12:17-18` (`merge`), so `org REV 12:18` resolves to `esv-2016 REV 12:17` while `org REV 13:1` resolves cleanly to `esv-2016 REV 13:1`.
2. **Matching `eng` NT boundaries:** `ACT 19` has 41 verses, `2CO 13` has 14 verses (`13:12-13` split, `13:14` final benediction), and `3JN 1` has 15 verses (`3JN 1:14-15` split).
3. **Critical-text NT omissions:** 17 textual-variant verses are omitted from the main text and noted in footnotes (`inFootnote: true`): `MAT 12:47` plus all 16 standard NA/UBS critical-text omissions (`MAT 17:21` through `ROM 16:24`).

## Fingerprint note

`esv-2016` shares the exact same 66-book chapter-maximum SHA-256 fingerprint (`sha256:81603053bb33d962064daf937bec54aa8af3d0465335e22fc2655dd3189780dc`) as `yvp-59-esv`, `yvp-111-niv11`, and `yvp-100-nasb1995` because all four differ from `eng` only at `REV 12=17`. Their verse-level alignments diverge at `REV 12:17` vs `REV 13:1`, illustrating why chapter-count fingerprints do not substitute for verse-boundary verification.
