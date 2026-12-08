# Italian Diodati Bible 1885 (`yvp-54-db1885`) Final 11 Boundary Chapters Audit

- **Profile:** `yvp-54-db1885` (YouVersion ID `54`, Italian Diodati Bible 1885, `baseScheme: "eng"`)
- **Date:** 2026-12-08
- **Method:** Blind dual-agent alignment under Rubric v2 (`tools/swarm/chapter_pilot.py` + `tools/swarm/adjudicate.py`) comparing open-licensed eBible.org `ita1885` USFM (1,189/1,189 exact structural match with `registry/profiles/yvp-54-db1885.json`) against open-licensed eBible.org `engkjvcpb` USFM (`eng` chapter maxima).
- **Result:** **11/11 unanimous `consensus`** (`tier_1_llm_verified`, 241/241 source verses verified, 0 disputes). This completes 100% dual-agent verification of every flagged chapter in `yvp-54-db1885` (**0 remaining chapters** in `tools/swarm/triage.py`).
- **Zero Scripture text committed:** All temporary USFM archives and `.cache/` comparison packets were deleted immediately after deterministic adjudication.

## Newly Discovered Intra-Chapter Clause Shifts

Earlier structural boundary heuristics (`docs/audits/yvp-ot-hybrid-verification.md`) verified only the chapter-boundary shifts for `1SA 23-24` and `EZK 20-21`. Full verse-by-verse blind dual-agent inspection independently caught three interior clause-boundary `partial` shifts that structural heuristics could not detect:

1. **`1SA 23:15-16`:** DB1885 `1SA 23:15` maps to `eng 1SA 23:15a`; DB1885 `1SA 23:16` covers `eng 1SA 23:15b` (`16a -> 15b`) and `eng 1SA 23:16` (`16b -> 16`).
2. **`EZK 20:4-5`:** DB1885 `EZK 20:4` combines `eng EZK 20:4` (`4a -> 4`) with the opening clause of `eng EZK 20:5` (`4b -> 5a`); DB1885 `EZK 20:5` maps to `eng EZK 20:5b`.
3. **`EZK 21:7-8` (inside the `-5` shifted chapter):** After `EZK 21:1-5 -> EZK 20:45-49` and `EZK 21:6 -> EZK 21:1`, DB1885 `EZK 21:7` combines `eng EZK 21:2` (`7a -> 2`) with `eng EZK 21:3a` (`7b -> 3a`), DB1885 `EZK 21:8` maps to `eng EZK 21:3b`, and `EZK 21:9-37 -> EZK 21:4-32`.

## Verified Chapters & Packet Digests

| Chapter | DB1885 max | `eng` max | Source verses | Decision | Verified Rules (DB1885 -> `eng`) | Packet SHA-256 |
|---|---:|---:|---:|---|---|---|
| `1SA 23` | 28 | 29 | 28 | `consensus` | `23:15 -> 23:15a` (`partial`), `23:16a -> 23:15b` (`partial`), `23:16b -> 23:16` (`partial`) | `52d5713ac2947b84352799700b666be687796820752f0a678e8ffacd61e33fa5` |
| `1SA 24` | 23 | 22 | 23 | `consensus` | `24:1 -> 23:29` (`renumber`), `24:2-23 -> 24:1-22` (`parallel_range`) | `b142e7f06b1644d90ed257d8e72634b08f4109b3b4c39ea4cffb94ba5648fc6b` |
| `2CO 13` | 13 | 14 | 13 | `consensus` | `13:12 -> 13:12-13` (`merge`), `13:13 -> 13:14` (`renumber`) | `5a79f281cc104106404a8966c780e16880e6338a378dfaedf2ada3a601beb23f` |
| `EZK 20` | 44 | 49 | 44 | `consensus` | `20:4a -> 20:4`, `20:4b -> 20:5a`, `20:5 -> 20:5b` (`partial`) | `96a741c33fb670e52f8b88290c679ce4c6c436fbeb31c1128340b18dc3a4ce1c` |
| `EZK 21` | 37 | 32 | 37 | `consensus` | `21:1-5 -> 20:45-49`, `21:6 -> 21:1`, `21:7a -> 21:2`, `21:7b -> 21:3a`, `21:8 -> 21:3b`, `21:9-37 -> 21:4-32` | `4f634721053234b00080d6483f5ec38f3c5ccfa866ef1a39aa6f52f21c4e3135` |
| `HOS 11` | 11 | 12 | 11 | `consensus` | `11:1-11` exact (`11:12` opens `HOS 12:1`) | `a6d5fadf3073b5f070bcd58da5a9285439b9d35b010462bbe57bc9fd67432075` |
| `HOS 12` | 15 | 14 | 15 | `consensus` | `12:1 -> 11:12` (`renumber`), `12:2-15 -> 12:1-14` (`parallel_range`) | `8e7391a53f259af2d8364aa6c64c103584ec0424d082353599d070c24f4ed1b7` |
| `ISA 8` | 23 | 22 | 23 | `consensus` | `8:23 -> 9:1` (`renumber`) | `c5b0b2367771b28aa83811a47c66c34b46eb7aa28eb3ea873fcb02b9758ef98f` |
| `ISA 9` | 20 | 21 | 20 | `consensus` | `9:1-20 -> 9:2-21` (`parallel_range`) | `fda046994cd167f7942bfe4d1061e57478fad4567c0865eb96d881e231472e76` |
| `JON 1` | 16 | 17 | 16 | `consensus` | `1:1-16` exact (`1:17` opens `JON 2:1`) | `a1a7b4d3a9aef896f642365030cc9b1a3ab15faa0a8da6bbccfd811e88cf5e29` |
| `JON 2` | 11 | 10 | 11 | `consensus` | `2:1 -> 1:17` (`renumber`), `2:2-11 -> 2:1-10` (`parallel_range`) | `45dc60e4b31cbdcd35012baeee8d3436e3b3589988c66b007698f1f8110a6235` |

## Invariant & Conformance Checks

- `python3 tools/check_invariants.py --node yvp-54-db1885`: 10,763 forward checks, 870 reverse resolutions, 818 round trips, 658 declared bijection checks, 0 failures.
- Conformance vectors added in `conformance/v1/yvp-italian-db1885-boundaries-final.json`.
