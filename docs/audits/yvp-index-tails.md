# Partial books: live index replay, 2026-12-24

The [discrepancy audit](yvp-index-reconciliation.md) at `6e76c12` flagged
46 editions. For 43 of them the original index fingerprint was correct,
but the sparse overlay inherited the ends of 159 books from the base scheme.
Explicit zero maxima remove **1,956 unindexed chapters** (51,383 inherited
verse positions). For instance, `yvp-1116-bgs` stops at `EXO 20`; a request
from `EXO 21:1` must not return a successful identity link.

This is a `tier_0_mechanical` bounds correction. It establishes no verse
equivalence and leaves every existing bridge, omission, mapping and abstention
unchanged. An absent chapter in the index tells us nothing about the contents
of the preceding chapter. Zero maxima are source gaps, not completed reviews.

## Evidence and replay

1. Run `python3 tools/yvp/index_audit.py --live --limit 46` at `6e76c12`
   with Platform access. For an individual ID on either revision, use
   `--live --bible-id ID` instead. The source is the full edition-specific
   `https://api.youversion.com/v1/bibles/{id}/index`, not a sample passage.
2. Require the raw observed digest to equal the archived `recorded` digest,
   matching book sets, no bridge or decision conflicts, and only missing
   trailing chapters after terminal adjustment. Reject any delta in a
   present chapter, internal gap or existing explicit maximum.
3. For each terminal marker below, check `/v1/bibles/{id}/passages/{BOOK}.{CH}?format=html`
   with `tools/yvp/passage_markers.py`. The final non-overlapping printed
   interval must match the existing bridge exactly. Retain its inclusive
   end rather than the index's opening position. No passage text is retained.
4. Reconstruct the corrected table via `tools/yvp/index_audit.py::profile_table`.
   Its fingerprint must equal `bridgeAdjusted`. Replacing just the listed
   terminal ends with their starts must also reproduce the **original**
   raw fingerprint. This second check holds independently of the updated
   registry digest. Only the 21 editions with these bridges need a new
   fingerprint. The other 22 retain their original one.

## Follow-up editions

These three editions were held out of the first pass. The
[second replay](yvp-index-replay.md) resolved each one, including a separate
[Tampuan marker audit](yvp-tampuan-notices.md). The original findings were:

- `yvp-2545-brb`: the current index adds `1JN`, `2JN`, `3JN`, `GAL`, `JHN`,
  `JUD` and `REV` relative to the profile. The 40-chapter Psalm tail alone
  does not reproduce the original receipt.
- `yvp-2718-tpu`: the index adds `EST` and changes 516 common-book chapter
  maxima. Review the edition and base before adopting any new counts.
- `yvp-42-cpdv`: the `SIR 52` tail is accompanied by a pre-existing
  `EST` abstention declared on both sides with no `EST` in `vul`. Check
  the parent book convention before retiring the discrepancy.

## Removed tails by edition

Ranges below are chapter numbers unless a colon denotes a terminal verse
marker. The latter were verified, not removed.

- `yvp-1116-bgs`: EXO 21-40. Terminal markers: 1CO 5:12-13.
- `yvp-1214-knf`: EXO 35-40, LEV 24-27.
- `yvp-1271-spsntpo`: GEN 7-50, JOS 7-24. Terminal markers: 1CO 5:12-13.
- `yvp-1280-ssd`: PSA 52-150. Terminal markers: 1CO 5:12-13.
- `yvp-1281-bhl`: DAN 7-12.
- `yvp-1295-acu`: PSA 148-150. Terminal markers: 1CO 5:12-13, MAT 23:38-39, REV 12:17-18.
- `yvp-1333-nuydbl`: GEN 12-50.
- `yvp-1350-cpyb`: 1KI 19-22, 2CH 25-36, 2SA 13-24, DAN 8-12, EZK 29-48, EZR 7-10, ISA 62-66, JER 34-52, LEV 21-27, LUK 12-24, MIC 6-7, MRK 10-16, NUM 32-36, PSA 149-150.
- `yvp-1375-gvn`: 2KI 21-25, 2SA 13-24, DAN 7-12, EXO 36-40, EZR 10, HAG 2, ISA 54-66, JDG 17-21, JER 26-52, JOB 20-42, MAL 4, NEH 9-13. Terminal markers: 1CO 5:12-13.
- `yvp-1482-mpx`: EZR 9-10. Terminal markers: 1CO 5:12-13.
- `yvp-1561-xtnntplus`: EXO 26-40.
- `yvp-1572-tuo`: JDG 17-21. Terminal markers: 1CO 5:12-13.
- `yvp-1739-gnwpb`: 2CH 34-36, 2SA 8-24, DAN 10-12, GEN 47-50, HOS 12-14, ISA 62-66, JDG 3-21, JER 32-52, JOB 39-42, JON 4, LEV 21-27, MIC 6-7, NUM 28-36, PSA 140-150, ZEC 12-14. Terminal markers: 1CO 5:12-13, MRK 7:36-37.
- `yvp-1890-did`: EXO 25-40.
- `yvp-2052-kbo`: EXO 21-40.
- `yvp-2136-prq`: 1KI 19-22, 2CH 25-36, 2SA 13-24, DAN 10-12, EZK 29-48, EZR 7-10, ISA 62-66, JER 34-52, LEV 21-27, MIC 6-7, NUM 32-36, PSA 149-150.
- `yvp-2394-sml`: PSA 149-150. Terminal markers: 1CO 5:12-13.
- `yvp-2400-jao`: ACT 2-28, ROM 9-16.
- `yvp-2402-yij`: LUK 16-24.
- `yvp-2403-dji`: GEN 32-50.
- `yvp-2522-gba`: EXO 21-40.
- `yvp-2530-pev`: 2SA 22-24, PSA 122-150. Terminal markers: 1CO 5:12-13, ACT 15:40-41, ROM 16:25-27.
- `yvp-2544-blt`: EXO 21-40. Terminal markers: 1CO 5:12-13.
- `yvp-2571-aly`: 2SA 19-24. Terminal markers: JHN 5:45-47.
- `yvp-2576-tex`: EXO 21-40.
- `yvp-2646-eko`: EXO 21-40, PSA 134-150.
- `yvp-266-qvs`: PSA 140-150. Terminal markers: 1CO 5:12-13.
- `yvp-2751-diq`: PSA 24-150.
- `yvp-2752-tkr`: 2KI 3-25, DAN 8-12, HEB 12-13, LUK 19-24, NUM 22-36.
- `yvp-288-tbl`: EZK 48, EZR 9-10, JDG 17-21, LAM 4-5, LEV 24-27, NEH 11-13. Terminal markers: 1CO 5:12-13.
- `yvp-3295-knt`: GEN 12-50. Terminal markers: 1CO 5:12-13, MRK 9:50-51.
- `yvp-3364-havots`: 1KI 20-22, 1SA 23-31, 2SA 8-24, DAN 4-12, DEU 19-34, EZR 2-10, GEN 23-50, ISA 54-66, JDG 4-21, JER 26-52, JOS 24, PRO 17-31, PSA 101-150.
- `yvp-3508-cbrpb`: 2SA 24, DAN 10-12, EZK 38-48, EZR 8-10, JDG 17-21, LEV 24-27, NEH 10-13, NUM 28-36, ZEC 10-14. Terminal markers: 1CO 5:12-13, REV 12:17-18.
- `yvp-3560-kiu`: PSA 24-150.
- `yvp-3574-tof`: 1KI 17-22, 2KI 24-25, 2SA 8-24, ACT 5-28, DEU 19-34, EXO 21-40, ISA 62-66, LEV 25-27, NUM 22-36, PSA 120-150. Terminal markers: 1CO 5:12-13.
- `yvp-4781-sa-otp`: DAN 5-12, DEU 19-34, GEN 44-50, ISA 58-66, JER 26-52, PRO 17-31, PSA 118-150.
- `yvp-519-arl`: 1KI 22, 2CH 8-36, 2SA 20-24, GEN 50, LEV 27. Terminal markers: 1CO 5:12-13.
- `yvp-522-mcd`: 2SA 23-24, NUM 34-36, PSA 146-150. Terminal markers: 1CO 5:12-13.
- `yvp-567-con`: 2SA 13-24, EZR 7-10, HOS 12-14, JDG 17-21, JER 39-52, JOL 3, JOS 24, LEV 27, NEH 10-13, NUM 32-36, PRO 27-31, PSA 141-150, ZEC 14.
- `yvp-597-jiv`: LAM 4-5. Terminal markers: 1CO 5:12-13.
- `yvp-823-vulg`: SIR 52.
- `yvp-929-kew`: GEN 23-50. Terminal markers: 1CO 5:12-13.
- `yvp-96-mg1865`: MAL 4.
