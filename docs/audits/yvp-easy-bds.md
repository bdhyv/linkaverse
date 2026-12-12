# Live Chapter Verification Audit: EasyEnglish Bible 2024 (`yvp-2079-easy`) & La Bible du Semeur (`yvp-21-bds`)

- **Date:** 2026-12-11
- **Protocol:** `tools/swarm/chapter_pilot.py` + `tools/swarm/adjudicate.py` (Rubric v2, blind dual-worker alignment, deterministic adjudication)
- **Tier:** `tier_1_llm_verified` (`15/15` unanimous consensus, `456` verified rows, `0` disputes)
- **Source witness:** Live YouVersion Platform API (`/v1/bibles/{id}/passages/{BOOK}.{CH}`), compared against live YVP anchors (`12` ASV/`eng` and `100` NASB1995/`eng` for TR-complete NT chapters). Zero Scripture text retained; temporary `.cache/yvp_flagship_4/` purged immediately after adjudication.

## Summary of Structural Findings

1. **`yvp-2079-easy` (EasyEnglish Bible 2024, YVP `2079`, `base=eng`) — 0 remaining in triage:**
   - **All 6 `maxVerseOverrides` repaired as false truncations:** Live YVP HTML proved that `1CH 25`, `1CO 5`, `2CH 35`, `DAN 10`, `EZK 36`, and `ROM 8` are full-length chapters terminating in printed verse bridges (`1CH 25:9-31`, `1CO 5:12-13`, `2CH 35:26-27`, `DAN 10:20-21`, `EZK 36:37-38`, `ROM 8:38-39`). Removed all six false `maxVerseOverrides`, added all verified terminal `bridges`, and updated `fingerprint` to `sha256:9163486d3a6aa558ce69d07e5b389df7360cb7d7cdcd818924bf0a4bbb538e4c`.
   - `MRK 9`: both blind workers unanimously verified that printed bridges `MRK 9:43-44` and `MRK 9:45-46` omit the TR clauses of `MRK 9:44` and `MRK 9:46` (translating `9:43` and `9:45` only). Existing bridge markers are retained unchanged pending resolution of cross-edition policy dispute `data/disputes/cross-edition/nt-critical-text-bridges.json` (see `docs/DISPUTES.md`).
2. **`yvp-21-bds` (La Bible du Semeur, French, YVP `21`, `base=org`) — 0 remaining in triage:**
   - **`1CH 25` false truncation repaired + hidden mid-verse split caught:** Removed false `maxVerseOverrides` `1CH 25: 10`, added verified terminal bridge `1CH 25:10-31`, updated `fingerprint` to `sha256:492af18a7357a7112142639fef87d03ed64769fae17c77f796ea5e2327fdc521`, and recorded the unanimously verified mid-verse boundary shift between `1CH 25:9` and `1CH 25:10-31` (`1CH 25:9 -> 1CH 25:9a`, `1CH 25:10a -> 1CH 25:9b`, `1CH 25:10b -> 1CH 25:10`).
   - All 7 critical-text NT omission chapters (`ACT 28`, `JHN 5`, `MAT 17`, `MAT 18`, `MRK 9`, `MRK 15`, `ROM 16`) unanimously verified as `exact` on every present verse with zero hidden intra-chapter clause shifts.

## Packet Adjudication Ledger

| Profile | Chapter | Decision | Tier | Rows | Packet SHA-256 |
| --- | --- | --- | --- | ---: | --- |
| `yvp-2079-easy` | `1CH 25` | `consensus` | `tier_1_llm_verified` | 9 | `01d54ee79ede8bd3a92e64818ec491dd4cabaf49315e4904ae791b47dbed5816` |
| `yvp-2079-easy` | `1CO 5` | `consensus` | `tier_1_llm_verified` | 12 | `f0e0bfc91ef1283b2ff095e4cbeadc77a3d698890ca03a123daedfb3ab8e4ec8` |
| `yvp-2079-easy` | `2CH 35` | `consensus` | `tier_1_llm_verified` | 26 | `5f14a2cca60f0e43a1f7aecdb7e83e566914abe24acabd1340ac857ba3feac56` |
| `yvp-2079-easy` | `DAN 10` | `consensus` | `tier_1_llm_verified` | 20 | `91859bf967ce857536e953a7a3f7d693b284abeca54ea544d89d1e39dd7609af` |
| `yvp-2079-easy` | `EZK 36` | `consensus` | `tier_1_llm_verified` | 37 | `513621b558599e7f7ef9eb297727ae3a2d4849cbcbe10d7312d365946893509a` |
| `yvp-2079-easy` | `MRK 9` | `consensus` | `tier_1_llm_verified` | 48 | `2ce5d556e1309e314c3cb4a4a462ee29162db0d50b72b610a60424a59d84aa9f` |
| `yvp-2079-easy` | `ROM 8` | `consensus` | `tier_1_llm_verified` | 38 | `46bcdb4c0bb4f921b23fd9f8e62f824f56329eb5c5326d4de53d29d48ba21f1b` |
| `yvp-21-bds` | `1CH 25` | `consensus` | `tier_1_llm_verified` | 10 | `a489c12c1718c5a4c2b1476610071b80e8285b8df28bbf745730a601ea0417fd` |
| `yvp-21-bds` | `ACT 28` | `consensus` | `tier_1_llm_verified` | 30 | `9dad8ac5b5dc4c372c5afa0c451d9b13471fc982a777444f0b3f65a67a35f0d9` |
| `yvp-21-bds` | `JHN 5` | `consensus` | `tier_1_llm_verified` | 46 | `a2e3ebe17c0bbf995477ad06916d889671608e8fba7ca4c0790c8160f8a9dab5` |
| `yvp-21-bds` | `MAT 17` | `consensus` | `tier_1_llm_verified` | 26 | `2cf720d64d24fe8cdb031237d8f0f9aeea20362e3ef290274e63d96ec743e73f` |
| `yvp-21-bds` | `MAT 18` | `consensus` | `tier_1_llm_verified` | 34 | `64cfd319758442db0da480c484fd6caa762a8ce522d08a3736b22bd34c5109db` |
| `yvp-21-bds` | `MRK 9` | `consensus` | `tier_1_llm_verified` | 48 | `62725dc936e5834ab8f252ce7055ca7ee859130a4e0c7e66d2c1da14485540e0` |
| `yvp-21-bds` | `MRK 15` | `consensus` | `tier_1_llm_verified` | 46 | `bf82e9f0577e0941ecb48dee08cac78a6ed007c73d9ac1816681541d03facdf0` |
| `yvp-21-bds` | `ROM 16` | `consensus` | `tier_1_llm_verified` | 26 | `2484c6c8396f5f2b314e8902594e4bebfff1f8568f5b324afa3abd17ea312c00` |
