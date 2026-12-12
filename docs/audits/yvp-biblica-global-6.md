# Live Chapter Verification Audit: Six Global YVP Editions (CSLAV, NBV-P, NAV, CCB, NBLA, LBLA)

- **Date:** 2026-12-11
- **Protocol:** `tools/swarm/chapter_pilot.py` + `tools/swarm/adjudicate.py` (Rubric v2, blind dual-worker alignment, deterministic adjudication)
- **Tier:** `tier_1_llm_verified` (17/18 unanimous consensus; 1 chapter honestly held on worker disagreement)
- **Source witness:** Live YouVersion Platform API (`/v1/bibles/{id}/passages/{BOOK}.{CH}`), compared against live YVP anchors (`12` ASV/`eng`, `1932` FBV/`eng` for `REV 12-13`, `126` NTR/`rso` 13-verse anchor for `2CO 13`). Zero Scripture text retained; temporary `.cache/yvp_biblica_6/` purged immediately after adjudication.

## Summary of Structural Findings

1. **`yvp-45-cslav` (Church Slavonic Bible, YVP `45`, `base=rso`) — 0 remaining in triage:**
   - `2CO 13` (14 verses vs `rso` 13 verses): unanimously verified `2CO 13:12 -> 13:12a`, `2CO 13:13 -> 13:12b` (`partial`), `2CO 13:14 -> 13:13` (`renumber`).
2. **`yvp-1966-nbv-p` (Brazilian Portuguese: New Living Bible, YVP `1966`, `base=eng`) — 0 remaining in triage:**
   - `1SA 20` (43 verses vs `eng` 42): unanimously verified `1SA 20:42 -> 20:42a`, `1SA 20:43 -> 20:42b` (`partial`).
   - `JDG 5` (32 verses vs `eng` 31): unanimously verified `JDG 5:31 -> 5:31a`, `JDG 5:32 -> 5:31b` (`partial`).
   - `REV 12-13` (**heuristic bug repaired**): corrected earlier `REV 13:1 -> REV 12:18-13:1` override. Both blind workers unanimously verified from live text that `NBV-P` combines `eng REV 12:17-18` inside `REV 12:17` (`merge`), while `REV 13:1-18` maps `exact` 1:1 (causing `REV 13` to exit triage cleanly with zero overrides).
3. **`yvp-101-nav` (New Arabic Version, YVP `101`, `base=eng`) — 0 remaining in triage:**
   - `1TI 6` (22 verses vs `eng` 21): unanimously verified `1TI 6:21 -> 6:21a`, `1TI 6:22 -> 6:21b` (`partial`).
   - `ACT 15`: confirmed genuine printed bridge `ACT 15:25-26`, and caught two intra-chapter clause shifts unanimously (`ACT 15:13 -> 13a`, `15:14a -> 13b`, `15:14b -> 14`; and `ACT 15:17a -> 17`, `15:17b -> 18a`, `15:18 -> 18b`).
   - `REV 12-13`: caught intra-chapter clause shift `REV 12:7 -> 7a`, `12:8a -> 7b`, `12:8b -> 8`, and confirmed `REV 13:1 -> REV 12:18-13:1`.
4. **`yvp-36-ccb` (Chinese Contemporary Bible 2022 Simplified, YVP `36`, `base=eng`) — 4/5 consensus, 1 held:**
   - **Three false `maxVerseOverrides` repaired:** Live YVP HTML proved `DEU 13`, `JUD 1`, and `PSA 116` are full-length chapters terminating in printed verse bridges (`DEU 13:17-18`, `JUD 1:24-25`, `PSA 116:18-19`), plus internal bridge `DEU 13:12-13`. Removed the three false `maxVerseOverrides`, added all four verified `bridges`, and updated `fingerprint` to `sha256:9163486d3a6aa558ce69d07e5b389df7360cb7d7cdcd818924bf0a4bbb538e4c`.
   - `MRK 9`: both blind workers unanimously verified that printed bridges `MRK 9:43-44` and `MRK 9:45-46` omit the TR clauses of `MRK 9:44` and `MRK 9:46` (translating `9:43` and `9:45` only). Existing bridge markers are retained unchanged pending resolution of cross-edition policy dispute `data/disputes/cross-edition/nt-critical-text-bridges.json` (see `docs/DISPUTES.md`).
   - `MRK 7` (**held**): blind workers agreed on bridge `MRK 7:25-26` covering `7:25-26`, but disagreed on whether `MRK 7:21-22` is `exact` (Worker A) or exhibits an intra-chapter clause shift (Worker B). Per deterministic rubric v2, `yvp-36-ccb MRK 7` is not promoted to `verified-chapters.json` and remains queued in triage.
5. **`yvp-103-nbla` (Nueva Biblia de las Américas, YVP `103`, `base=eng`) and `yvp-89-lbla` (La Biblia de las Américas, YVP `89`, `base=eng`) — 0 remaining in triage:**
   - Unanimously confirmed `REV 12:1-17` exact and `REV 13:1 -> REV 12:18-13:1` in both Spanish editions.

## Packet Adjudication Ledger

| Profile | Chapter | Decision | Tier | Rows | Packet SHA-256 |
| --- | --- | --- | --- | ---: | --- |
| `yvp-101-nav` | `1TI 6` | `consensus` | `tier_1_llm_verified` | 22 | `3c428dcc964a8705dbd52ddf2467bc4c128d5324e12c5ad5949c3cd038a81882` |
| `yvp-101-nav` | `ACT 15` | `consensus` | `tier_1_llm_verified` | 40 | `80ec700b1e00a7523a0942d6de6f0206848aa9b5020d0dcb60244854a79d8a94` |
| `yvp-101-nav` | `REV 12` | `consensus` | `tier_1_llm_verified` | 17 | `4a1aa0d4ee2956825643a76ec1a3b9c9b7dcab53e012fa620197d71389e570b9` |
| `yvp-101-nav` | `REV 13` | `consensus` | `tier_1_llm_verified` | 18 | `cf9fb25f8b801f076482af29e6e27d02507b387979bcf59c22efcb818251aaf8` |
| `yvp-103-nbla` | `REV 12` | `consensus` | `tier_1_llm_verified` | 17 | `bb940d9b6e9257ca31ccbb89b9eae1c88659fc6ed4e77af83790bd879a1e4fe3` |
| `yvp-103-nbla` | `REV 13` | `consensus` | `tier_1_llm_verified` | 18 | `cb8209cf3d35d42f851c388f21501c6ad893b624573ea77a94a76aefb08d0130` |
| `yvp-1966-nbv-p` | `1SA 20` | `consensus` | `tier_1_llm_verified` | 43 | `292d6e9ac8315b1fca129d1a5d064181f195babf9b945057fa037669b8c4d0ef` |
| `yvp-1966-nbv-p` | `JDG 5` | `consensus` | `tier_1_llm_verified` | 32 | `672ddff90f9a3c5118cf0db33b13822b01683dc1ca4ebcbf6b770464e2ebecde` |
| `yvp-1966-nbv-p` | `REV 12` | `consensus` | `tier_1_llm_verified` | 17 | `845b9df864ff5ae63969563fc93920fd6b4dc18d534aa2c3fa88a2eb5aaa7dde` |
| `yvp-1966-nbv-p` | `REV 13` | `consensus` | `tier_1_llm_verified` | 18 | `c3d4469dbe9d3d4757ea9ab4447719909a7843628d48541cc2e795d551e6661b` |
| `yvp-36-ccb` | `DEU 13` | `consensus` | `tier_1_llm_verified` | 16 | `f3d8d525db8bd962e9721111b113ffec1893f128ef500fb858a8bb2a153c9d81` |
| `yvp-36-ccb` | `JUD 1` | `consensus` | `tier_1_llm_verified` | 24 | `fd444b9157b9b1b9d1355daeb1181906cb245918a47a375698b085caac61370d` |
| `yvp-36-ccb` | `MRK 7` | `dispute` (held) | `null` | 36 | `d1be80d4816980139406349740566090ffc9c8c8addf37f2ec934c79257f2371` |
| `yvp-36-ccb` | `MRK 9` | `consensus` | `tier_1_llm_verified` | 48 | `03c5b3556cc3f0066b1ac721ce418c62e47d0a975f556c5a93a778a38cd31ea6` |
| `yvp-36-ccb` | `PSA 116` | `consensus` | `tier_1_llm_verified` | 18 | `c11dd39b8bd3988b551ca90626dc19b6132d653e6d1b8bb1d208a2c4d2d2d7f0` |
| `yvp-45-cslav` | `2CO 13` | `consensus` | `tier_1_llm_verified` | 14 | `19722224e2f0544a534eb936a754c54444c74604c67a026ea1d57c11497aeaa3` |
| `yvp-89-lbla` | `REV 12` | `consensus` | `tier_1_llm_verified` | 17 | `7def3683864ee1549025608a3358404b4fe817521653d7517c999e264406dd6e` |
| `yvp-89-lbla` | `REV 13` | `consensus` | `tier_1_llm_verified` | 18 | `6f363c406a440f28cafbf33f56052ab8099ff5f0c2f29c56ef4cefbe88eaeeb9` |
