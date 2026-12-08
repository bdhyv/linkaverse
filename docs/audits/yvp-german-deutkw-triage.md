# German Kautzsch und Weizsaecker 1906 (`yvp-2200-deutkw`) Triage Audit

Date: 2026-12-08
Tier: `tier_1_llm_verified` (rubric v2 unanimous blind dual-worker consensus)
Profile: `yvp-2200-deutkw` (YouVersion Bible ID `2200`, Kautzsch und Weizsaecker 1906, `de`, base scheme `org`)
Target corpus: Open-licensed eBible.org `deutkw` USFM (verified `1,189/1,189` exact chapter-max match, `0` omissions, `0` bridges against `registry/profiles/yvp-2200-deutkw.json`)
Anchor corpora: Open-licensed eBible.org `deu1951`, `engojb`, and `hbo` (Westminster Leningrad Codex) USFM chapters matching `data/compiled/schemes/org.json` maxima 100% on each packet

All temporary verse blocks were kept strictly under gitignored `.cache/` during verification and deleted immediately after deterministic adjudication. Zero Scripture text is stored in this document or repository.

## Method

1. Extracted structural maxima from `deutkw` via `tools/extract_structure.py` and verified `1,189/1,189` exact chapter-max identity with `registry/profiles/yvp-2200-deutkw.json`.
2. Prepared all 18 flagged chapters (`tools/swarm/run_pilot.py chapter --prepare`) against exact `org`-scheme anchor chapters (`deu1951`, `engojb`, or `hbo`), including adjacent-chapter anchor windows for `JON 1-2`, `NUM 25-26`, and `REV 12-13`.
3. Dispatched two independent blind worker pairs over the identical rubric v2 packets (`Batch 1`: 9 chapters; `Batch 2`: 9 chapters), returning only structural coordinates, relation kinds, confidence scores, and adjacent/boundary check verdicts.
4. Adjudicated all 18 packets deterministically via `tools/swarm/run_pilot.py chapter --responses`:
   - **16 chapters (347 source verses)** achieved unanimous `decision: "consensus"`, `tier: "tier_1_llm_verified"`, `rubricVersion: 2`, with `0` disputes and `verified` on every adjacent/boundary check.
   - **2 chapters (`EXO 5` and `NEH 7`)** routed to `decision: "dispute"` under rubric v2 even though both workers agreed on all coordinates (`EXO 5:11` received `boundaryCheck: "ambiguous"` from one worker; `NEH 7:73` received `boundaryCheck: "insufficient_context"` from both workers because `NEH 8` was outside the packet window). Both chapters are intentionally left unapplied and remain in the triage queue.
5. Applied the 16 consensus chapters' `mappingOverrides` to `registry/profiles/yvp-2200-deutkw.json`, rebuilt `web/bundle.json`, and verified zero failures on `tools/check_invariants.py --node yvp-2200-deutkw` (`12,681` forward checks, `188` reverse resolutions, `176` round-trips, `140` declared bijection checks, full browser-engine parity).

## Packet Summary

| Chapter | `deutkw` max | `org` max | Anchor corpus | Rows | Adjudication | Packet SHA-256 |
| --- | ---: | ---: | --- | ---: | --- | --- |
| `1CH 12` | 40 | 41 | `engojb` | 40 | `consensus` | `41345cf87755f808e23a44dcb117bfb1dc18cd7113f09631dddc1c400ef88efd` |
| `1CO 14` | 39 | 40 | `deu1951` | 39 | `consensus` | `889dc00724fd9f66e4c685ed30033de11044ec36303a3473f9e09537012aecd8` |
| `2CH 21` | 19 | 20 | `deu1951` | 19 | `consensus` | `5476a7ca032e1742981405cf9741037eface5160df822aaaa5d7f64adfbbc186` |
| `DEU 5` | 30 | 33 | `deu1951` | 30 | `consensus` | `23126a105776eaa1a3f1a16b006f4b800bafff91e38d2ca92d23437526582c61` |
| `EXO 5` | 22 | 23 | `deu1951` | 22 | `dispute` (held) | `d69170ec8c69f41783aa298fc8557c12b83b23582d5027052510d68896233f2f` |
| `ISA 31` | 8 | 9 | `deu1951` | 8 | `consensus` | `64fa304f7e24111b754ba9e7c125e27c2ab24d9f212b5d9a88dfd2ca6da4738b` |
| `ISA 38` | 21 | 22 | `deu1951` | 21 | `consensus` | `24fe1f138e1b52b537331fa366f1628fbea2e1b1ccb6d684060a9d1398c9ac17` |
| `JHN 10` | 41 | 42 | `deu1951` | 41 | `consensus` | `7e1770910d7cd0854899bc7cdfdb0deff1588b370ed096659f82f13e36983d60` |
| `JHN 15` | 25 | 27 | `deu1951` | 25 | `consensus` | `64d622653260662c0856f4359efe08c2226a534cad60d5b192242bd7b69715cf` |
| `JON 1` | 15 | 16 | `engojb` | 15 | `consensus` | `bbebf8ec20e669c515626f0e2aa87c65ea6d89add588bd419eaf1292b4d0995d` |
| `MAT 14` | 35 | 36 | `deu1951` | 35 | `consensus` | `5f5a8a5cf24c92acb65695c3f16a3d88cea25003d236208fa14bfdde180b2346` |
| `NEH 7` | 73 | 72 | `hbo` | 73 | `dispute` (held) | `7a30b4c3270144c90a9e3d01217970f507cdb58b9aad5089ab3fa67a45a93fe5` |
| `NUM 25` | 18 | 19 | `engojb` | 18 | `consensus` | `288543d977e935eb8985c4699f7d7cdb52d4db3223774be2b2fb813dbe7c8def` |
| `PSA 2` | 13 | 12 | `deu1951` | 13 | `consensus` | `ac4ee0d92ac4e8278bc2e71ed287c8c1c3f7b360b04a69f712739572712bf8c5` |
| `PSA 54` | 8 | 9 | `engojb` | 8 | `consensus` | `13b3063450a383ed29400e972040072976ccf0667c78cbf1b024b05137e57426` |
| `PSA 64` | 12 | 11 | `engojb` | 12 | `consensus` | `843565421e77925f008f5b0dc164c9d8f325e5c5fa0d7b734c23560014cee0fe` |
| `PSA 127` | 6 | 5 | `deu1951` | 6 | `consensus` | `0428b42f6459ae660cf7c5595f9bfb6cea0d81ef01edf8598b3882ac3993adf7` |
| `REV 12` | 17 | 18 | `engojb` | 17 | `consensus` | `bb77ca6b7f2093240dce6217222d8addb3bd12f59602b495b9e2dba1560228d5` |

Applied total: 16 chapters, 347 source verses, 0 disputes. Held for follow-up: `EXO 5`, `NEH 7`.

## Verified Structural Mappings (`yvp-2200-deutkw` -> `org`)

- `1CH 12`: `1CH 12:4 -> 1CH 12:4-5` (`merge`), `1CH 12:5-40 -> 1CH 12:6-41` (`parallel_range`).
- `1CO 14`: `1CO 14:39 -> 1CO 14:39-40` (`merge`).
- `2CH 21`: `2CH 21:14 -> 2CH 21:14-15` (`merge`), `2CH 21:15-19 -> 2CH 21:16-20` (`parallel_range`).
- `DEU 5`: `DEU 5:17 -> DEU 5:17-20` (`merge`), `DEU 5:18-30 -> DEU 5:21-33` (`parallel_range`).
- `ISA 31`: `ISA 31:8 -> ISA 31:8-9` (`merge`).
- `ISA 38`: `ISA 38:1-21` are all `exact`; `maxVerseOverrides` (`21`) cleanly leaves `org ISA 38:22` `unmapped`.
- `JHN 10`: `JHN 10:41 -> JHN 10:41-42` (`merge`).
- `JHN 15`: `JHN 15:3a -> JHN 15:3`, `JHN 15:3b -> JHN 15:4a`, `JHN 15:4 -> JHN 15:4b` (`partial`), `JHN 15:25 -> JHN 15:25-27` (`merge`).
- `JON 1`: `JON 1:15 -> JON 1:15-16` (`merge`).
- `MAT 14`: `MAT 14:34 -> MAT 14:34-35` (`merge`), `MAT 14:35 -> MAT 14:36` (`renumber`).
- `NUM 25`: `NUM 25:1-18` are all `exact` (complementing existing `NUM 26:1a -> NUM 25:19`).
- `PSA 2`: `PSA 2:12 -> PSA 2:12a`, `PSA 2:13 -> PSA 2:12b` (`partial`).
- `PSA 54`: `PSA 54:3 -> PSA 54:3-4` (`merge`), `PSA 54:4-8 -> PSA 54:5-9` (`parallel_range`).
- `PSA 64`: `PSA 64:5 -> PSA 64:5a`, `PSA 64:6 -> PSA 64:5b` (`partial`), `PSA 64:7-12 -> PSA 64:6-11` (`parallel_range`).
- `PSA 127`: `PSA 127:1 -> PSA 127:1a`, `PSA 127:2 -> PSA 127:1b` (`partial`), `PSA 127:3-6 -> PSA 127:2-5` (`parallel_range`).
- `REV 12`: `REV 12:2a -> REV 12:2`, `REV 12:2b -> REV 12:3a`, `REV 12:3 -> REV 12:3b`, `REV 12:7 -> REV 12:7a`, `REV 12:8a -> REV 12:7b`, `REV 12:8b -> REV 12:8` (`partial`); `maxVerseOverrides` (`17`) cleanly leaves `org REV 12:18` `unmapped`.
