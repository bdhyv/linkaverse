# Dual-agent triage verification: Geneva (`yvp-2163-enggnv`) and WEBUS (`yvp-206-engwebus`)

Date: 2026-12-07
Methodology: Rubric v2 chapter pilot (`tools/swarm/run_pilot.py chapter`) with two independent blind workers over open-licensed eBible.org USFM corpora (`enggnv`, `engwebu`, `eng-asv`) confirmed structurally identical to the YouVersion Platform profile chapter maxima. All verse text remained inside the gitignored `.cache/` directory and was discarded after adjudication.

## Summary

All **9 chapters (222 source verses)** reached unanimous dual-agent consensus (`tier_1_llm_verified`, 0 disputes, all adjacent and boundary checks `verified`).

| Profile | Chapter | Anchor witness | Source verses | Confidence | Packet SHA-256 | Consensus mapping rules |
|---|---|---|---:|---|---|---|
| `yvp-2163-enggnv` | `JOB 38` | `eng-asv` (12) | 38 | 100-100 | `332ff8417ae917cde0762cee4d38ebfd0eda7589729c0046005a1784748d7b7d` | `JOB 38:1-38` exact |
| `yvp-2163-enggnv` | `JOB 39` | `eng-asv` (12) | 38 | 100-100 | `3a1d64ee0b98fe2b6054dc5b0aa4db9851fef9df186aa14e3ce82f0d87f53e86` | `JOB 39:1-3 -> 38:39-41`, `39:4-33 -> 39:1-30`, `39:34-38 -> 40:1-5` |
| `yvp-2163-enggnv` | `JOB 40` | `eng-asv` (12) | 28 | 100-100 | `b310584501ca31808872d7c7ea24a6738b1fe5e9a6d773b3ec612afc09077b28` | `JOB 40:1-19 -> 40:6-24`, `40:20-28 -> 41:1-9` |
| `yvp-2163-enggnv` | `JOB 41` | `eng-asv` (12) | 25 | 100-100 | `7705fbaf13134e3bb4cbd304e30cf3ea024543391cacb9a71344ada4465d4841` | `JOB 41:1-25 -> 41:10-34` |
| `yvp-2163-enggnv` | `SNG 5` | `eng-asv` (12) | 17 | 100-100 | `299992edab8952b0ffddd1c49bb437e8d28df49b1d1feec8021fa12c6da729cb` | `SNG 5:1-16` exact; `SNG 5:17 -> 6:1` |
| `yvp-2163-enggnv` | `SNG 6` | `eng-asv` (12) | 12 | 100-100 | `4ce6a9afa0886ab93bb87dd6b09ecb21cd53d9077d442d8e8a97600ccf123a09` | `SNG 6:1-12 -> 6:2-13` |
| `yvp-2163-enggnv` | `HAG 1` | `eng-asv` (12) | 14 | 100-100 | `7bb03c440674a2862d89a3c661cbfe148c323d914bbcb99d91d8c77643725284` | `HAG 1:1-14` exact |
| `yvp-2163-enggnv` | `HAG 2` | `eng-asv` (12) | 24 | 100-100 | `61fa495cc4d89202df7b8b125a9cff76ceb75908415dd0b20a1ee180a9311690` | `HAG 2:1 -> 1:15`, `HAG 2:2-24 -> 2:1-23` |
| `yvp-206-engwebus` | `ROM 14` | `enggnv` (2163) | 26 | 99-100 | `7607c324db360ad2d0e41c57d6b4d27ef28744d422e7467b417706ec82f23dc1` | `ROM 14:1-23` exact; `ROM 14:24-26 -> 16:25-27` |

## Structural notes

- **Geneva Job 38-41 (`yvp-2163-enggnv`):** Closed 129-verse 4-chapter boundary cascade (`38 + 38 + 28 + 25 = 129` vs `eng` `41 + 30 + 24 + 34 = 129`), 100% bijective with zero gaps or overlaps.
- **Geneva Song of Solomon 5-6 (`yvp-2163-enggnv`):** Closed 29-verse 2-chapter boundary shift (`17 + 12 = 29` vs `eng` `16 + 13 = 29`).
- **Geneva Haggai 1-2 (`yvp-2163-enggnv`):** Closed 38-verse 2-chapter boundary shift (`14 + 24 = 38` vs `eng` `15 + 23 = 38`).
- **WEBUS Romans 14 and 16 (`yvp-206-engwebus`):** Places the Byzantine Romans doxology at `ROM 14:24-26` (`= eng ROM 16:25-27`). In `engwebu` USFM, `ROM 16:25` carries only a footnote cross-reference (empty after stripping `\f...\f*`), so `yvp-206-engwebus` records `unmapped` (`side: "source"`, `reason: "editorial_reordering"`) on `ROM 16:25` to prevent collision with `eng ROM 16:25`, matching `registry/profiles/web.json`.
