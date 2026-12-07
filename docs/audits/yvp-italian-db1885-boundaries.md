# Italian Diodati 1885 (`yvp-54-db1885`) Cross-Chapter Boundary Audit

Date: 2026-12-07
Tier: `tier_1_llm_verified` (rubric v2 unanimous blind dual-worker consensus)
Profile: `yvp-54-db1885` (YouVersion Bible ID `54`, Diodati Bible 1885, `it`, base scheme `eng`)
Target corpus: Open-licensed eBible.org `ita1885` USFM (verified `1,189/1,189` exact chapter-max match, `0` omissions, `0` bridges against `registry/profiles/yvp-54-db1885.json`)
Anchor corpus: Open-licensed eBible.org `engkjvcpb` USFM (pure `eng` chapter maxima across all 11 chapters)

All temporary verse blocks were held strictly under gitignored `.cache/` during verification and deleted immediately after deterministic adjudication. Zero Scripture text is stored in this document or repository.

## Method

1. Extracted structural maxima from `ita1885` via `tools/extract_structure.py` and verified `1,189/1,189` exact chapter-max identity with `registry/profiles/yvp-54-db1885.json`.
2. Prepared 11 official rubric v2 packets (`tools/swarm/run_pilot.py chapter --prepare`) covering five closed multi-chapter boundary groups (`COL 3-4`, `ECC 11-12`, `EXO 35-36`, `NUM 12-13`, `JOB 38-40`) with full cross-chapter `eng` anchor windows (`JOB 38-41` for Job).
3. Dispatched two independent blind workers (`Worker A` and `Worker B`) over the identical packets, translating Italian verses privately and returning only structural coordinates, relation kinds, confidence scores, and adjacent/boundary checks.
4. Adjudicated all 11 packets deterministically via `tools/swarm/run_pilot.py chapter --responses`. Every single row across all 11 chapters (`284/284` source verses) achieved `decision: "consensus"`, `tier: "tier_1_llm_verified"`, `rubricVersion: 2`, with zero disputes and `adjacentCheck: "verified"` / `boundaryCheck: "verified"` on every row.
5. Applied the resulting `mappingOverrides` to `registry/profiles/yvp-54-db1885.json`, rebuilt `web/bundle.json`, and verified zero failures on `tools/check_invariants.py --node yvp-54-db1885` (`10,388` forward checks, `711` reverse resolutions, `662` round-trips, `530` declared bijection checks, full browser-engine parity).

## Packet Summary

| Chapter | DB1885 max | `eng` max | Anchor window | Rows | Decision | Packet SHA-256 |
| --- | ---: | ---: | --- | ---: | --- | --- |
| `COL 3` | 26 | 25 | `COL 3-4` (43) | 26 | `consensus` | `582e66b6449666e5bdbd1dc6ab80f96910d3a2df1e1c941ff1e6b4a42383a8e2` |
| `COL 4` | 17 | 18 | `COL 3-4` (43) | 17 | `consensus` | `b1d55b199c0094c5af4ec7c2bc87147471649cb846923a23b0aa67327e19cdbf` |
| `ECC 11` | 8 | 10 | `ECC 11-12` (24) | 8 | `consensus` | `3eb95fefc86f89c2890cc382af7b27e9af384d6f45bf427c369efdf34c8ca8b8` |
| `ECC 12` | 16 | 14 | `ECC 11-12` (24) | 16 | `consensus` | `89194ee5e9c153ac6cde8fa7e33c2e86af88635d94134ef89f0e75fe7d57147e` |
| `EXO 35` | 36 | 35 | `EXO 35-36` (73) | 36 | `consensus` | `7cb76c50191657509df08f70afa71e940dbb1fa3580efaf1071e9bef15eadc88` |
| `EXO 36` | 37 | 38 | `EXO 35-36` (73) | 37 | `consensus` | `ac085dc114c5a4db665fd6144cad8e52227abda1c5f0c05e7cb682ceb037242f` |
| `NUM 12` | 15 | 16 | `NUM 12-13` (49) | 15 | `consensus` | `2e5846268541c315a7ba31388704a09277e82ea29e65f0da539e18a92a2aa5fc` |
| `NUM 13` | 34 | 33 | `NUM 12-13` (49) | 34 | `consensus` | `111c04d93ce067134393e1099a702926a3f3be6fd774cce69010255723615046` |
| `JOB 38` | 38 | 41 | `JOB 38-41` (129) | 38 | `consensus` | `993337a93e705e1b9f0f831b8c550e75cc51208bb549545f0ad1d08222911744` |
| `JOB 39` | 38 | 30 | `JOB 38-41` (129) | 38 | `consensus` | `72aa2d55fe8c9fea8bed57f396c44121163d23ea0be85b71bac26d346fd3a8cb` |
| `JOB 40` | 19 | 24 | `JOB 38-41` (129) | 19 | `consensus` | `0f067be077503e0faf9f50ebd92319fd78ab71e6fadae6c3ef31376760df5723` |

Total: 11 chapters, 284 source verses, 0 disputes.

## Verified Structural Mappings (`yvp-54-db1885` -> `eng`)

### Colossians 3-4
- `COL 3:1-25` -> `COL 3:1-25` (`exact`)
- `COL 3:26` -> `COL 4:1` (`renumber`)
- `COL 4:1-17` -> `COL 4:2-18` (`parallel_range`)

### Ecclesiastes 11-12
- `ECC 11:1-8` -> `ECC 11:1-8` (`exact`)
- `ECC 12:1-2` -> `ECC 11:9-10` (`parallel_range`)
- `ECC 12:3-16` -> `ECC 12:1-14` (`parallel_range`)

### Exodus 35-36
Both blind workers independently identified three intra-chapter clause-boundary splits inside `EXO 36` in addition to the +1 chapter-boundary shift at `EXO 35:36`. These would have been missed by naive verse-count arithmetic alone:
- `EXO 35:1-35` -> `EXO 35:1-35` (`exact`)
- `EXO 35:36` -> `EXO 36:1` (`renumber`)
- `EXO 36:1-2` -> `EXO 36:2-3` (`parallel_range`)
- `EXO 36:3a` -> `EXO 36:4` (`partial`)
- `EXO 36:3b` -> `EXO 36:5a` (`partial`)
- `EXO 36:4` -> `EXO 36:5b` (`partial`)
- `EXO 36:5-12` -> `EXO 36:6-13` (`parallel_range`)
- `EXO 36:13` -> `EXO 36:14a` (`partial`)
- `EXO 36:14a` -> `EXO 36:14b` (`partial`)
- `EXO 36:14b` -> `EXO 36:15` (`partial`)
- `EXO 36:15-35` -> `EXO 36:16-36` (`parallel_range`)
- `EXO 36:36a` -> `EXO 36:37` (`partial`)
- `EXO 36:36b` -> `EXO 36:38a` (`partial`)
- `EXO 36:37` -> `EXO 36:38b` (`partial`)

### Numbers 12-13
- `NUM 12:1-15` -> `NUM 12:1-15` (`exact`)
- `NUM 13:1` -> `NUM 12:16` (`renumber`)
- `NUM 13:2-34` -> `NUM 13:1-33` (`parallel_range`)

### Job 38-40
- `JOB 38:1-38` -> `JOB 38:1-38` (`exact`)
- `JOB 39:1-3` -> `JOB 38:39-41` (`parallel_range`)
- `JOB 39:4-33` -> `JOB 39:1-30` (`parallel_range`)
- `JOB 39:34-38` -> `JOB 40:1-5` (`parallel_range`)
- `JOB 40:1-19` -> `JOB 40:6-24` (`parallel_range`)
- Note: `JOB 41` in `yvp-54-db1885` has 34 verses matching `eng`, closing the 3-chapter block cleanly (`38 + 38 + 19 = 95 = 41 + 30 + 24`).
