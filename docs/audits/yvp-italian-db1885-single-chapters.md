# Italian Diodati 1885 (`yvp-54-db1885`) Single-Chapter Overrides Audit

Date: 2026-12-08
Tier: `tier_1_llm_verified` (rubric v2 unanimous blind dual-worker consensus)
Profile: `yvp-54-db1885` (YouVersion Bible ID `54`, Diodati Bible 1885, `it`, base scheme `eng`)
Target corpus: Open-licensed eBible.org `ita1885` USFM (verified `1,189/1,189` exact chapter-max match, `0` omissions, `0` bridges against `registry/profiles/yvp-54-db1885.json`)
Anchor corpus: Open-licensed eBible.org `engkjvcpb` USFM (`eng` chapter maxima matched on all 20 chapters)

All temporary verse blocks were held strictly under gitignored `.cache/` during verification and deleted immediately after deterministic adjudication. Zero Scripture text is stored in this document or repository.

## Method & Highlights

1. Prepared all 20 remaining unmapped single-chapter `maxVerseOverrides` of `yvp-54-db1885` as official rubric v2 packets (`tools/swarm/run_pilot.py chapter --prepare`).
2. Dispatched two independent blind worker pairs (`Batch 1`: 10 chapters; `Batch 2`: 10 chapters), translating Italian verses privately and returning only structural coordinates, relation kinds, confidence scores, and adjacent/boundary check verdicts.
3. Adjudicated all 20 packets deterministically via `tools/swarm/run_pilot.py chapter --responses`: **`20/20` unanimous `consensus`, `tier_1_llm_verified`, `628/628` source verses, `0` disputes**.
4. In addition to the expected verse merges/splits accounting for the +-1 chapter maxima, both blind workers independently identified four intra-chapter clause-boundary `partial` pairs (`1KI 22:21-22`, `2CO 1:13-14`, `ACT 19:1-2`, and `EZK 16:2-3`) and confirmed `PSA 18:1` merges `eng PSA 18:1-2` (shifting `PSA 18:2-49 -> PSA 18:3-50`).
5. Applied all 42 verified `mappingOverrides` to `registry/profiles/yvp-54-db1885.json`, rebuilt `web/bundle.json`, and verified zero failures on `tools/check_invariants.py --node yvp-54-db1885` (`10,712` forward checks, `882` reverse resolutions, `829` round-trips, `662` declared bijection checks, full browser-engine parity). Every single `maxVerseOverrides` entry in `yvp-54-db1885` now has verified `mappingOverrides`.

## Packet Summary

| Chapter | DB1885 max | `eng` max | Rows | Adjudication | Packet SHA-256 |
| --- | ---: | ---: | ---: | --- | --- |
| `1CH 20` | 7 | 8 | 7 | `consensus` | `64e5b2f130afc2951953d7bbde694d6a306f86c6b1c4c096f6ad5be33b1dc33f` |
| `1KI 22` | 54 | 53 | 54 | `consensus` | `0a99e31c50e4f9b21887c8c502580626df7cd8fc1774401ddc6db21143709a05` |
| `1SA 20` | 43 | 42 | 43 | `consensus` | `9eb70472787e7c52bd7196104623c00284498fc8182672ebf816fb8c404b587a` |
| `1SA 30` | 30 | 31 | 30 | `consensus` | `811db5f41993555f71ab4c308b3fcd14ffb00b75a5f846d7c4a7458a234c8759` |
| `2CO 1` | 23 | 24 | 23 | `consensus` | `a0d13ce6690868b9a7a23703711b49aaf1c683083bd3a80797a2f384803ade4e` |
| `2SA 20` | 25 | 26 | 25 | `consensus` | `b0011392b4445d583d24413d91bd69b1a2e3b0120c9b08e5a84c5acc289874d9` |
| `ACT 19` | 40 | 41 | 40 | `consensus` | `53d1984678fb494731028b223834e58968cf9cee95be07030a0187678b4bce02` |
| `DEU 4` | 48 | 49 | 48 | `consensus` | `45be877ac01bfe6aeaf7e8032a814e8c931cc402fe61726859e2f00cbe95994e` |
| `EZK 16` | 62 | 63 | 62 | `consensus` | `2e7ee6f93563a44f68446211848abe05ebb66e9dfc878291e1e6dd4b941ee18d` |
| `GAL 3` | 30 | 29 | 30 | `consensus` | `0eb491eae44ec21f2c0c6e0c49723a41b3a8898f7b8fae588803ad95650d5d37` |
| `GEN 35` | 30 | 29 | 30 | `consensus` | `8c8adc26a9b2f179fe2aac1189ceb4e1ce3ba02355df670152b4cec86fd82f83` |
| `ISA 21` | 16 | 17 | 16 | `consensus` | `8b634f36e85e97ce765bd848be90ae2f2f8fd250f0900ceab2f922b37aba5ca2` |
| `ISA 50` | 10 | 11 | 10 | `consensus` | `d9403479a47a3b50721fa87aca9100f948bb7034978f34774cdb1b08606afe17` |
| `JDG 5` | 32 | 31 | 32 | `consensus` | `49312d6f70caf9785b04a6f727dd3a0e1e7c9701dee091f193986f7313d3c86d` |
| `JER 16` | 20 | 21 | 20 | `consensus` | `8c72e401cc90609ee0b632b6b8f6816bd0f1fff537965ddedb2bf6d86311c5fa` |
| `JER 20` | 17 | 18 | 17 | `consensus` | `19cc28f0b48dce395d68e63cf5b44544c8484f8ed976680a633b9d2ca532426b` |
| `MRK 9` | 51 | 50 | 51 | `consensus` | `7151995ddf1d6ca216d0644dda63d6dfbc6c8113ff5d0300f8e6e3c83f59f103` |
| `NUM 8` | 25 | 26 | 25 | `consensus` | `b2974254cda2d27a08d8bf631bf662f08239086fca7957e27bb10bb0da444066` |
| `PSA 18` | 49 | 50 | 49 | `consensus` | `eb42dda6dcc3d3f021be9f5199ebe94efeae2de5ba7aa7fefa8ed752ca9a4bc2` |
| `REV 7` | 16 | 17 | 16 | `consensus` | `e882c5f9120aace8e1e4550e084f59159606910e8ead32a0e6e6f0267cdb3861` |

Total: 20 chapters, 628 source verses, 0 disputes.

## Verified Structural Mappings (`yvp-54-db1885` -> `eng`)

- `1CH 20`: `1CH 20:7 -> 20:7-8` (`merge`).
- `1KI 22`: `22:21a -> 22:21`, `22:21b -> 22:22a`, `22:22 -> 22:22b` (`partial`); `22:43 -> 22:43a`, `22:44 -> 22:43b` (`partial`); `22:45-54 -> 22:44-53` (`parallel_range`).
- `1SA 20`: `20:42 -> 20:42a`, `20:43 -> 20:42b` (`partial`).
- `1SA 30`: `30:30 -> 30:30-31` (`merge`).
- `2CO 1`: `1:13 -> 1:13a`, `1:14a -> 1:13b`, `1:14b -> 1:14` (`partial`); `1:23 -> 1:23-24` (`merge`).
- `2SA 20`: `20:25 -> 20:25-26` (`merge`).
- `ACT 19`: `19:1a -> 19:1`, `19:1b -> 19:2a`, `19:2 -> 19:2b` (`partial`); `19:40 -> 19:40-41` (`merge`).
- `DEU 4`: `4:48 -> 4:48-49` (`merge`).
- `EZK 16`: `16:2a -> 16:2`, `16:2b -> 16:3a`, `16:3 -> 16:3b` (`partial`); `16:62 -> 16:62-63` (`merge`).
- `GAL 3`: `3:28 -> 3:28a`, `3:29 -> 3:28b` (`partial`); `3:30 -> 3:29` (`renumber`).
- `GEN 35`: `35:22 -> 35:22a`, `35:23 -> 35:22b` (`partial`); `35:24-30 -> 35:23-29` (`parallel_range`).
- `ISA 21`: `21:16 -> 21:16-17` (`merge`).
- `ISA 50`: `50:10 -> 50:10-11` (`merge`).
- `JDG 5`: `5:31 -> 5:31a`, `5:32 -> 5:31b` (`partial`).
- `JER 16`: `16:20 -> 16:20-21` (`merge`).
- `JER 20`: `20:17 -> 20:17-18` (`merge`).
- `MRK 9`: `9:50 -> 9:50a`, `9:51 -> 9:50b` (`partial`).
- `NUM 8`: `8:25 -> 8:25-26` (`merge`).
- `PSA 18`: `18:1 -> 18:1-2` (`merge`); `18:2-49 -> 18:3-50` (`parallel_range`).
- `REV 7`: `7:16 -> 7:16-17` (`merge`).
