# New International Version 2011 (`yvp-111-niv11`) Complete Verification Audit

- **Profile:** `yvp-111-niv11` (YouVersion ID `111`, New International Version 2011, `en`, `baseScheme: "eng"`)
- **Date:** 2026-12-09
- **Method:** Live YouVersion Platform API verse-block comparison (`tools/yvp/fetch_chapter_pair.py`) under Blind Dual-Agent Rubric v2 (`tools/swarm/chapter_pilot.py` + `tools/swarm/adjudicate.py`) across all 17 remaining triage chapters (593 printed target verses + 16 footnote-only critical-text omissions). Anchors: live YVP `12` (`ASV`, full Textus Receptus verse count on the 15 NT omission chapters) and live YVP `1932` (`FBV`, exact `eng` maxima on `REV 12:18` and `REV 13:18`).
- **Result:** **17/17 unanimous `consensus`** (`tier_1_llm_verified`, 593/593 printed source verses verified, 0 disputes). `yvp-111-niv11` now stands at **0 remaining chapters** in `tools/swarm/triage.py`.
- **Zero Scripture text committed:** All temporary `.cache/` verse blocks and packets were deleted immediately after adjudication.

## Key Structural Findings

1. **Three newly discovered intra-chapter clause-boundary shifts in NIV11 vs `eng`:** Both independent blind workers caught three clause-boundary shifts in live NIV11 (cross-checked against `ASV` and `NASB1995` to confirm `eng` standard placement):
   - **`ACT 15:17-18`:** NIV11 `ACT 15:17` includes the opening clause of `eng ACT 15:18` (`15:17a -> 15:17`, `15:17b -> 15:18a`, `15:18 -> 15:18b`).
   - **`ACT 24:18-19`:** NIV11 moves the closing subject clause of `eng ACT 24:18` to the start of `ACT 24:19` (`24:18 -> 24:18a`, `24:19a -> 24:18b`, `24:19b -> 24:19`).
   - **`MRK 7:21-22`:** NIV11 places the verse break inside the vice list earlier than `eng`/`ASV` (`7:21 -> 7:21a`, `7:22a -> 7:21b`, `7:22b -> 7:22`).
2. **All 16 critical-text omissions confirmed live:** Every declared omission (`ACT 8:37`, `ACT 15:34`, `ACT 24:7`, `ACT 28:29`, `JHN 5:4`, `LUK 17:36`, `LUK 23:17`, `MAT 17:21`, `MAT 18:11`, `MAT 23:14`, `MRK 7:16`, `MRK 9:44`, `MRK 9:46`, `MRK 11:26`, `MRK 15:28`, `ROM 16:24`) renders as a footnote-only marker in live NIV11 HTML, with surrounding printed verses staying aligned.
3. **`REV 12-13` confirmed live:** `REV 12:1-17` is exact and `REV 13:1` opens with `eng REV 12:18` (`REV 13:1 -> REV 12:18-13:1`).

## Verified Chapters & Packet Digests

| Chapter | Printed verses | Live Omitted Markers | Decision | Non-exact Rules (NIV11 -> `eng`) | Packet SHA-256 |
|---|---:|---|---|---|---|
| `ACT 8` | 39 | `ACT 8:37` | `consensus` | none | `7db8d6aed071684cee42f51a8a1d69d447b3a3e021b08456e99b3adff0ca3eef` |
| `ACT 15` | 40 | `ACT 15:34` | `consensus` | `15:17a -> 15:17`, `15:17b -> 15:18a`, `15:18 -> 15:18b` (`partial`) | `8395c9f712809affbe0fa449ab3b5f523e96c4369734bac1974a50cd14ec6a35` |
| `ACT 24` | 26 | `ACT 24:7` | `consensus` | `24:18 -> 24:18a`, `24:19a -> 24:18b`, `24:19b -> 24:19` (`partial`) | `ab5e27349fb0ac0821032f63a8936a480b3df658aba35369f609762d3827ebdf` |
| `ACT 28` | 30 | `ACT 28:29` | `consensus` | none | `62c2b427f9eeec0d9fe6b78a47f65266348cbb63d7da239fef07f5c5036f9436` |
| `JHN 5` | 46 | `JHN 5:4` | `consensus` | none | `cb1a56c23be06e37074fbb2d2d50218115e1df56f003272e17d42e7ed701eabf` |
| `LUK 17` | 36 | `LUK 17:36` | `consensus` | none | `b5b1f01eb175e4b95f5a3268606b0e0fef40fb525163a4a60343ccf9680e708a` |
| `LUK 23` | 55 | `LUK 23:17` | `consensus` | none | `e6b065fe9d71586a0373da7abdef641441408159daaf5bbb21dc8fcb789221a6` |
| `MAT 17` | 26 | `MAT 17:21` | `consensus` | none | `dbef60d405be9bf68ca50df0d695db42f76886238e49272dce027fbc43e3fcd8` |
| `MAT 18` | 34 | `MAT 18:11` | `consensus` | none | `66ed2111391986b14e71439183823c6e02c2384ee01257c8437948ecb51e715b` |
| `MAT 23` | 38 | `MAT 23:14` | `consensus` | none | `ab0b06ca803d1fb94070a5223c1666500f998f73fecc276c51cfed41212fedba` |
| `MRK 7` | 36 | `MRK 7:16` | `consensus` | `7:21 -> 7:21a`, `7:22a -> 7:21b`, `7:22b -> 7:22` (`partial`) | `8ac98ceac4ce6d79909153ba2c188b46521ef13ca7bd58e5a2265289aea0d217` |
| `MRK 9` | 48 | `MRK 9:44`, `MRK 9:46` | `consensus` | none | `37975e62ebe0d470f12a0650f91edb103b0ee6a4c24a84c9bf1211eb12704f06` |
| `MRK 11` | 32 | `MRK 11:26` | `consensus` | none | `2f0d296bf7f2e920aafb54df3955532b2e0fc88f26a3dbf699c2bceb9a25f2d7` |
| `MRK 15` | 46 | `MRK 15:28` | `consensus` | none | `d5d2d0a9a76ffd26fdec402295acf9f6f3f2863d371b2891f3a76e4fc46ab3d9` |
| `REV 12` | 17 | none | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `8851cb94e0e85ea923af015d104dd43806eb3dfffe7974ff40fd78c10d2f39e8` |
| `REV 13` | 18 | none | `consensus` | `REV 13:1 -> REV 12:18-13:1` (`split`) | `bc8a114d09ae29c2c549275adc82b6e603a1e9bb35415f0f0f165af45968f74c` |
| `ROM 16` | 26 | `ROM 16:24` | `consensus` | none | `49e62a16041ac4bd69d6d2a63022971664ca08c5bc31c8b6186690a846807ade` |

## Invariant & Conformance Checks

- `python3 tools/check_invariants.py --node yvp-111-niv11`: 9,771 forward checks, 53 reverse resolutions, 21 round trips, 0 failures.
- Conformance vectors added in `conformance/v1/yvp-111-niv11-complete.json`.
