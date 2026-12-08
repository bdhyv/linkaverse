# Berean Standard Bible (`yvp-3034-bsb`) Complete NT Triage Audit

Date: 2026-12-08
Tier: `tier_1_llm_verified` (rubric v2 unanimous blind dual-worker consensus)
Profile: `yvp-3034-bsb` (YouVersion Bible ID `3034`, Berean Standard Bible, `en`, base scheme `eng`)
Target corpus: Open-licensed CC0 eBible.org `engbsb` USFM (verified `1,189/1,189` exact chapter-max match, `16/16` exact omissions, `0` bridges against `registry/profiles/yvp-3034-bsb.json`)
Anchor corpora: Open-licensed eBible.org `engkjvcpb` USFM (15 NT critical-text chapters) and `engojb` USFM (`3JN 1` with 15 verses and `REV 12-13` with 18+18 verses matching `eng` maxima)

All temporary verse blocks were kept strictly under gitignored `.cache/` during verification and deleted immediately after deterministic adjudication. Zero Scripture text is stored in this document or repository.

## Summary & Bug Fix

1. Verified all 17 flagged chapters of `yvp-3034-bsb` (`589/589` present source verses) via two independent blind worker pairs and deterministic adjudication (`tools/swarm/run_pilot.py chapter --responses`), reaching `17/17` unanimous `decision: "consensus"`, `tier: "tier_1_llm_verified"`, `rubricVersion: 2`, with `0` disputes.
2. **Correction to `REV 12-13`:** Both blind workers independently confirmed that BSB merges `eng REV 12:18` into `REV 12:17` (`REV 12:17 -> REV 12:17-18`, `merge`) rather than into `REV 13:1`. Replaced the earlier erroneous `REV 13:1 -> REV 12:18-13:1` rule in `registry/profiles/yvp-3034-bsb.json`, bringing `yvp-3034-bsb` into full parity with curated `registry/profiles/bsb.json`.
3. Confirmed `3JN 1:14 -> 3JN 1:14-15` (`merge`) and confirmed that all present verses surrounding the 16 omitted NT critical-text verses (`ACT 8:37`, `ACT 15:34`, `ACT 24:7`, `ACT 28:29`, `JHN 5:4`, `LUK 17:36`, `LUK 23:17`, `MAT 17:21`, `MAT 18:11`, `MAT 23:14`, `MRK 7:16`, `MRK 9:44`, `MRK 9:46`, `MRK 11:26`, `MRK 15:28`, `ROM 16:24`) align 1:1 (`exact`) with `eng`.
4. With all 17 flagged chapters verified and the erroneous `REV 13` rule removed, `yvp-3034-bsb` now has **0 remaining chapters** in the triage queue.

## Packet Summary

| Chapter | Target rows | Anchor rows | Finding | Adjudication | Packet SHA-256 |
| --- | ---: | ---: | --- | --- | --- |
| `3JN 1` | 14 | 15 | `3JN 1:14 -> 1:14-15` (`merge`) | `consensus` | `9bcb2b26f898a1af46289fb611fcff18de3b2dfc8452b51dbb34b50fee30e78d` |
| `ACT 8` | 39 | 40 | `exact` (omits `8:37`) | `consensus` | `dd64d80d35a605bc08a6c0caec79bdaa3a1d83edc75dfd333c67747731ea046e` |
| `ACT 15` | 40 | 41 | `exact` (omits `15:34`) | `consensus` | `2ff7ccdcc862e821eaad629df90c272b65bef3d64940b8e58c5ce930be63fb28` |
| `ACT 24` | 26 | 27 | `exact` (omits `24:7`) | `consensus` | `2b825d74345fafc246b7da91ecec957032d4c3853d9347b2aed11574b70869e0` |
| `ACT 28` | 30 | 31 | `exact` (omits `28:29`) | `consensus` | `222a315f70be20e56d3771c1427ef53d9b44b42150643aa9c74d3ed7cd9596f4` |
| `JHN 5` | 46 | 47 | `exact` (omits `5:4`) | `consensus` | `1e5d60808e9653b6feaadb9854ac903d07922c196d0eded61a12d46d0f4a3b22` |
| `LUK 17` | 36 | 37 | `exact` (omits `17:36`) | `consensus` | `627e2b72750975bbb8170c535612ff7784a2853f37bbad9b73419d83aeaa369f` |
| `LUK 23` | 55 | 56 | `exact` (omits `23:17`) | `consensus` | `9a77dfdeb8b563dae08adc3aec535d17cb0eae7b45a93f8bed767a7947e44dbe` |
| `MAT 17` | 26 | 27 | `exact` (omits `17:21`) | `consensus` | `919473fc854bc14accc3f77c11f86bbb09dda43920257b9db0dae9261ed7d1cc` |
| `MAT 18` | 34 | 35 | `exact` (omits `18:11`) | `consensus` | `0bf9d670cd5940c15cf5dc697f6d75ae9d2bc503323c43a66fd72d97bb8b9837` |
| `MAT 23` | 38 | 39 | `exact` (omits `23:14`) | `consensus` | `ef371cb27a4add0e0dbae79c42811a6d2d0fe54e3769e4603589850cd4fec280` |
| `MRK 7` | 36 | 37 | `exact` (omits `7:16`) | `consensus` | `4b7df84726286f4b3abc0d9e4bea19390053c59a773b621809f462809509cf43` |
| `MRK 9` | 48 | 50 | `exact` (omits `9:44`, `9:46`) | `consensus` | `6995d4f8918a2d9e9f869d2b466040faa11dc53d3c1d52eec50f543a5f4541ba` |
| `MRK 11` | 32 | 33 | `exact` (omits `11:26`) | `consensus` | `6ef7423dadd0eb5ad273d406bf48fefc63aa5337216a1d545832e8a537b9764a` |
| `MRK 15` | 46 | 47 | `exact` (omits `15:28`) | `consensus` | `5dada90415226dc90e6dbebe8a11b553635dedd2e1824163a67cac92c4ed4498` |
| `REV 12` | 17 | 36 | `REV 12:17 -> 12:17-18` (`merge`) | `consensus` | `b7222ea684955d73d537c5081f3505a428bec24d4efb8db5bd13d79dd7152c1a` |
| `ROM 16` | 26 | 27 | `exact` (omits `16:24`) | `consensus` | `86784a0dafcaaae7031ad87f3cc79728bad949b03181af161b65ed1dfb7275e7` |

Total: 17 chapters, 589 source verses, 0 disputes.
