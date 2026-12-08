# English WMB, WMBBE, KJV, and ASV Complete Verification Audit

- **Profiles completed to 0 remaining triage chapters:**
  - `yvp-1209-wmb` (YouVersion ID `1209`, World Messianic Bible, `baseScheme: "eng"`)
  - `yvp-1207-wmbbe` (YouVersion ID `1207`, World Messianic Bible British Edition, `baseScheme: "eng"`)
  - `yvp-1-kjv` (YouVersion ID `1`, King James Version, `baseScheme: "eng"`)
  - `yvp-12-asv` (YouVersion ID `12`, American Standard Version, `baseScheme: "eng"`)
- **Date:** 2026-12-08
- **Method:** Blind dual-agent alignment under Rubric v2 (`tools/swarm/chapter_pilot.py` + `tools/swarm/adjudicate.py`) comparing open-licensed eBible.org USFM corpora (`engwmb`, `engwmbb`, `engkjvcpb`, `eng-asv`; each verified at 1,189/1,189 exact chapter-max match against its YVP profile) against open-licensed `eng-lsv` USFM (exact `eng` chapter maxima on all 5 chapters: `3JN 1:15`, `REV 12:18`, `REV 13:18`, `ROM 14:23`, `ROM 16:27`).
- **Result:** **16/16 unanimous `consensus`** (`tier_1_llm_verified`, 298/298 source verses verified, 0 disputes). All four profiles now have **0 remaining chapters** in `tools/swarm/triage.py`.
- **Zero Scripture text committed:** All temporary USFM archives and `.cache/` comparison packets were deleted immediately after adjudication.

## Key Structural Findings

- **Missing Byzantine Romans doxology repaired in `yvp-1209-wmb` and `yvp-1207-wmbbe`:** Both World Messianic Bible editions place the Romans doxology at `ROM 14:24-26` (`= eng ROM 16:25-27`, `parallel_range`), while `ROM 16:25` carries only a footnote cross-reference (`unmapped`, `side: "source"`, `reason: "editorial_reordering"`). Previously both profiles lacked `ROM 14`/`ROM 16` overrides.
- **`3JN 1` and `REV 12-13` confirmed text-by-text across all four editions:** `3JN 1:14` combines `eng 3JN 1:14-15`; `REV 12:1-17` is exact and `REV 13:1` opens with `eng REV 12:18` (unlike BSB where `REV 12:18` sits at the end of `REV 12:17`).

## Verified Profile-Chapters & Packet Digests

| Profile | Chapter | Source verses | Decision | Verified Rules (Source -> `eng`) | Packet SHA-256 |
|---|---|---:|---|---|---|
| `yvp-1-kjv` | `3JN 1` | 14 | `consensus` | `3JN 1:14a -> 1:14`, `1:14b -> 1:15` (`partial`) | `000cd50f8c67765899a0aca850631753d086735e6ec0ea4ed444ac55b251791a` |
| `yvp-1-kjv` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `f1184cb036d23c63807930fadfda52ea6394858cab36c384b36f80068b35f2e4` |
| `yvp-1-kjv` | `REV 13` | 18 | `consensus` | `REV 13:1a -> 12:18`, `13:1b -> 13:1` (`partial`) | `ebac6dcad69b15359f768b0284884d8cb2522aa780c23dc8da91ab2885da8d83` |
| `yvp-12-asv` | `3JN 1` | 14 | `consensus` | `3JN 1:14 -> 3JN 1:14-15` (`merge`) | `32689d76edc2f5e08f8fe49e8dcac56f2f97e75189f219211829564df7ad00cc` |
| `yvp-12-asv` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `93603dc0696329dfdc4b221a0a8882a3d51fa286554883c5b41fb3e6981b45ce` |
| `yvp-12-asv` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` (`merge`) | `9e0da7c553d52e6f64d96eba6f4bb82f7b2f65c0b583e418471a25eed1bc9fa8` |
| `yvp-1207-wmbbe` | `3JN 1` | 14 | `consensus` | `3JN 1:14 -> 3JN 1:14-15` (`merge`) | `218911699d7d022847295029927161a0b808d4956ca42bd76878b551295cc69b` |
| `yvp-1207-wmbbe` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `d5dc2fd497a4fbe26045f49f0cc7094ffc2df1082937446fd374d394f221638c` |
| `yvp-1207-wmbbe` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` (`merge`) | `0f2281579c431f7d3f772a4a4c74dff9b6eb857d0f66893c1733117ed3b5e94d` |
| `yvp-1207-wmbbe` | `ROM 14` | 26 | `consensus` | `ROM 14:24-26 -> ROM 16:25-27` (`parallel_range`) | `1eb8a0b1980b4cb77343c8472e37f1b9ebe42fb2ea4b42125d87f63613eb0e96` |
| `yvp-1207-wmbbe` | `ROM 16` | 25 | `consensus` | `ROM 16:25` `unmapped` (`editorial_reordering`) | `a3de1532c8fba1189e0115636587fc506170e899098f8843fc1d7fd1f36b20a4` |
| `yvp-1209-wmb` | `3JN 1` | 14 | `consensus` | `3JN 1:14 -> 3JN 1:14-15` (`merge`) | `108a2a7625c2f1ed6f24c8d970e1fcde762f14a755dba95403094f8ae9b7feaf` |
| `yvp-1209-wmb` | `REV 12` | 17 | `consensus` | `12:1-17` exact (`12:18` opens `REV 13:1`) | `a430bcf3da681ec894893ed3c5158577022a6224df36f17b2c9f10abf34acd1f` |
| `yvp-1209-wmb` | `REV 13` | 18 | `consensus` | `REV 13:1 -> REV 12:18-13:1` (`merge`) | `6660fd8ff069ec85b507a9d6c468452b43b4f8a3984ce88b4aab1189a9f67992` |
| `yvp-1209-wmb` | `ROM 14` | 26 | `consensus` | `ROM 14:24-26 -> ROM 16:25-27` (`parallel_range`) | `f7ce11d934a397543e0f992f845faa7a352bbd8cfee5493e573f373db035e704` |
| `yvp-1209-wmb` | `ROM 16` | 25 | `consensus` | `ROM 16:25` `unmapped` (`editorial_reordering`) | `c8898cb3c250dd28045891ecd8df04e470a592aef9f2a436f8b3bd1749e88bdf` |

## Invariant & Conformance Checks

- `yvp-1-kjv`: 9,672 forward checks, 14 round trips, 0 failures.
- `yvp-12-asv`: 9,696 forward checks, 14 round trips, 0 failures.
- `yvp-1209-wmb` and `yvp-1207-wmbbe`: 9,671 forward checks each, 22 round trips, 6 declared bijection checks, 0 bounds or round-trip failures (only the two expected Byzantine Romans doxology `target-order` reorders across `ROM 14:25-15:1` and `ROM 16:24-26`).
- Conformance vectors added in `conformance/v1/yvp-english-wmb-kjv-asv.json`.
