# Nine Major Global YouVersion Editions Complete Verification Audit

- **Profiles completed to 0 remaining triage chapters (6 languages):**
  - `yvp-113-nivuk11` (YouVersion ID `113`, NIV Anglicized 2011, `en`, `baseScheme: "eng"`)
  - `yvp-100-nasb1995` (YouVersion ID `100`, NASB 1995, `en`, `baseScheme: "eng"`)
  - `yvp-1588-amp` (YouVersion ID `1588`, Amplified Bible, `en`, `baseScheme: "eng"`)
  - `yvp-128-nvi-s` (YouVersion ID `128`, Nueva Versión Internacional 2025, `es`, `baseScheme: "eng"`)
  - `yvp-129-nvi` (YouVersion ID `129`, Nova Versão Internacional, `pt`, `baseScheme: "eng"`)
  - `yvp-4360-ptnvi` (YouVersion ID `4360`, Brazilian Portuguese NVI 2011, `pt`, `baseScheme: "eng"`)
  - `yvp-143-nrt` (YouVersion ID `143`, New Russian Translation 2023, `ru`, `baseScheme: "rsc"`)
  - `yvp-126-ntr` (YouVersion ID `126`, New Romanian Translation 2021, `ro`, `baseScheme: "eng"`)
  - `yvp-43-csbs` (YouVersion ID `43`, Chinese Standard Bible Simplified, `zh`, `baseScheme: "eng"`)
- **Date:** 2026-12-09
- **Method:** Live YouVersion Platform API verse-block comparison (`tools/yvp/fetch_chapter_pair.py`) under Blind Dual-Agent Rubric v2 (`tools/swarm/chapter_pilot.py` + `tools/swarm/adjudicate.py`). Anchors: live YVP `1932` (`FBV`, exact `eng` maxima on `1SA 20:42`, `2CO 13:14`, `REV 12:18`, `REV 13:18`) and live YVP `45` (`CSLAV`, exact `rsc` maxima on `ROM 14:26`, `ROM 16:24`).
- **Result:** **15/15 unanimous `consensus`** (`tier_1_llm_verified`, 294/294 source verses verified, 0 disputes). All nine profiles now have **0 remaining chapters** in `tools/swarm/triage.py`.
- **Zero Scripture text committed:** All temporary `.cache/` verse blocks and packets were deleted immediately after deterministic adjudication.

## Key Findings

- **New mapping added for Brazilian Portuguese NVI 2011 (`yvp-4360-ptnvi`):** `1SA 20` has 43 verses vs 42 in `eng`; both blind workers verified that `ptNVI` splits `eng 1SA 20:42` across `1SA 20:42` (`-> 20:42a`, `partial`) and `1SA 20:43` (`-> 20:42b`, `partial`).
- **`REV 12-13` confirmed live across `NIVUK11`, `NASB1995`, `AMP`, `NVI-S`, and `NVI`:** In all five editions, `REV 12:1-17` is exact and `REV 13:1` opens with `eng REV 12:18` (`REV 13:1 -> REV 12:18-13:1`).
- **`ROM 14` & `ROM 16` confirmed live in New Russian Translation 2023 (`yvp-143-nrt`, `baseScheme: "rsc"`):** `ROM 14:1-23` is exact and `ROM 16:25-27 -> rsc ROM 14:24-26` (`parallel_range`, matching modern critical-text placement).
- **`2CO 13` confirmed live in Romanian `NTR` (`yvp-126-ntr`) and Simplified Chinese `CSBS` (`yvp-43-csbs`):** `2CO 13:12 -> 2CO 13:12-13` (`merge`) and `2CO 13:13 -> 2CO 13:14` (`renumber`).

## Verified Profile-Chapters & Packet Digests

| Profile | Chapter | Source verses | Decision | Verified Rules (Source -> Base) | Packet SHA-256 |
|---|---|---:|---|---|---|
| `yvp-100-nasb1995` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `7bd1dc235a0280b8e2bfcc9d80f9c6cb75127ce1d17bed58addd7b8bb85621a8` |
| `yvp-100-nasb1995` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` | `ed99ca27976132c45835035780032e0fc979aa94b851971e9a25838f7fc64510` |
| `yvp-113-nivuk11` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `b2816267e5cdef8d07ed9678673b1675b524fe16e98a6fa322d027bffe7f13c6` |
| `yvp-113-nivuk11` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` | `4e4fc5fc5ac183229ba27b778e5c52ec7f000d07e7255eac1062cbb5b84d20cf` |
| `yvp-126-ntr` | `2CO 13` | 13 | `consensus` | `13:12 -> 13:12-13`, `13:13 -> 13:14` | `5a58badc50f1e4df060d87119cb3d4229e9e064eb7cd869e0740c0979a5aca01` |
| `yvp-128-nvi-s` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `bb08f2aef7df951955cdb6a336df9d9f0005bc070e63ae51bf3d02e4fd0bd803` |
| `yvp-128-nvi-s` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` | `db28f170c4455a68ee98e16b4bac95ba96189afc07f95cff234c5a8fa876afa8` |
| `yvp-129-nvi` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `2dec4da98e27ce7617d304fc9c6d4acbc5f2a90bb9b54bf48a2bde17ab6a1d2f` |
| `yvp-129-nvi` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` | `cfb6557a8ccda29b88b1855eb212adf77f7f0ecb8aafe0c27a52b30b1500d361` |
| `yvp-143-nrt` | `ROM 14` | 23 | `consensus` | `14:1-23` exact vs `rsc` | `7be01a59e67d8bbace37f0758fd88c2f8db9ddd6e9a66bfd4fc64fbaaedd1142` |
| `yvp-143-nrt` | `ROM 16` | 27 | `consensus` | `ROM 16:25-27 -> rsc ROM 14:24-26` (`parallel_range`) | `1eb7629f67a12db98c146f3a37465c210d2f7d6f3c58e4c74c8b70c48e1e0d67` |
| `yvp-1588-amp` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `86183c8277536fefb961961152d1f78bc0404031b092e87fcb24a1ddc39e958e` |
| `yvp-1588-amp` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` | `71198cca0e204a6d5a39cabb4f76bc9afe13d31ddfd566d880b84c77df9f468c` |
| `yvp-43-csbs` | `2CO 13` | 13 | `consensus` | `13:12 -> 13:12-13`, `13:13 -> 13:14` | `6de154f26f9c7015b88a5705def8c79e08c8bd70769a756ec081e050b856b6cd` |
| `yvp-4360-ptnvi` | `1SA 20` | 43 | `consensus` | `1SA 20:42 -> 20:42a`, `20:43 -> 20:42b` (`partial`) | `ddbab00e71df0704dec9f3685c6769c1a4294eabc1c7b3d238b13a9db3b29315` |

## Invariant & Conformance Checks

- `yvp-4360-ptnvi`: 9,653 forward checks, 10 round trips, 0 failures.
- `yvp-126-ntr`: 9,657 forward checks, 12 round trips, 0 failures.
- `yvp-43-csbs`: 9,660 forward checks, 13 round trips, 0 failures.
- `yvp-113-nivuk11`: 9,653 forward checks, 10 round trips, 0 failures.
- `yvp-143-nrt`: 25 forward checks, 25 round trips, 6 declared bijection checks, 0 bounds or round-trip failures (only the two expected Romans doxology `target-order` reorders across `ROM 16:24-26` and `ROM 14:25-15:1`).
- Conformance vectors added in `conformance/v1/yvp-global-9-editions.json`.
