# Scholarly disputes registry

Generated deterministically from `data/disputes/*/*.json` by `python3 tools/disputes.py render`. Do not edit by hand.

Total disputes: **60** (**45 open**: 7 edition chapters, 1 cross-edition policy, 37 base-scheme clusters; **15 closed**).

## How humans and agents submit or challenge a resolution

1. Pick one atomic dispute file under `data/disputes/` below. Every file conforms to [`spec/schemas/dispute.schema.json`](../spec/schemas/dispute.schema.json) and contains zero Scripture text.
2. Check the governing evidence bar in [`spec/dispute-policy.json`](../spec/dispute-policy.json) for the dispute's `policyClass`.
3. Evaluate at least two `alternativesConsidered`, cite verifiable witnesses (Platform Bible IDs + packet SHA-256, eBible IDs, MACULA/TAHOT word IDs, or TVTMS rows), apply any profile/patch change plus conformance vectors, and append a new entry to `history[]` (never edit or delete prior entries).
4. Regenerate this index and run all deterministic gates before opening a PR:

```bash
python3 tools/disputes.py render
python3 tools/disputes.py check
python3 tools/validate_repo.py
```

Any human scholar or higher-capability swarm with stronger witness evidence can challenge a closed ruling by opening a PR that appends a `challenged` or `reopened` event to `history[]`.

## Governance policy classes

| Policy class | Current authority | Minimum witnesses | Swarm graduation bar |
|---|---|---:|---|
| `class_a_multi_witness` | `human_required` | 3 | swarm_eligible: >= 20 golden cases, >= 95% blind agreement, 0 silent corruptions |
| `class_b_alignment_backed` | `human_required` | 2 | swarm_eligible: >= 25 golden cases, >= 95% blind agreement, 0 silent corruptions |
| `class_c_interpretive` | `human_required` | 2 | supermajority_with_dissent: >= 30 golden cases, >= 95% blind agreement, 0 silent corruptions |

## Open edition-chapter disputes (7)

| Dispute | Edition | Ref | Category | Policy class | Question |
|---|---|---|---|---|---|
| [`yvp-131-ost/DEU-23`](../data/disputes/yvp-131-ost/DEU-23.json) | `yvp-131-ost` | DEU 23 | `clause_boundary` | `class_a_multi_witness` | In Ostervald Deuteronomy 23:12-13, where verse 12 absorbs the opening clause of Original 23:14, should we apply subverse split rules (confirming with a second Ostervald witness)? |
| [`yvp-131-ost/GEN-32`](../data/disputes/yvp-131-ost/GEN-32.json) | `yvp-131-ost` | GEN 32 | `clause_boundary` | `class_c_interpretive` | In Ostervald Genesis 32, where verse 7 ends with a two-word speech introduction opening Original 32:9, should we split 32:7-8 with subverse rules or keep the whole-verse +1 shift? |
| [`yvp-131-ost/LEV-6`](../data/disputes/yvp-131-ost/LEV-6.json) | `yvp-131-ost` | LEV 6 | `clause_boundary` | `class_a_multi_witness` | In Ostervald Leviticus 6:29-30, where verse 30 absorbs the second clause of Original 6:22 plus 6:23, should we apply subverse split rules (confirming with a second Ostervald witness)? |
| [`yvp-42-cpdv/PSA-115`](../data/disputes/yvp-42-cpdv/PSA-115.json) | `yvp-42-cpdv` | PSA 115 | `acclamation_or_heading` | `class_c_interpretive` | In CPDV Psalm 115:1-10 -> ASV Psalm 116:10-19, should the opening acclamation in 115:1 and omitted closing acclamation in 115:10 be modeled as partial rules or whole-verse renumbering? |
| [`yvp-42-cpdv/PSA-147`](../data/disputes/yvp-42-cpdv/PSA-147.json) | `yvp-42-cpdv` | PSA 147 | `acclamation_or_heading` | `class_c_interpretive` | In CPDV Psalm 147:1-9 -> ASV Psalm 147:12-20, should the opening acclamation prefixed to 147:1 be modeled as a partial match or whole-verse renumbering? |
| [`yvp-823-vulg/PSA-115`](../data/disputes/yvp-823-vulg/PSA-115.json) | `yvp-823-vulg` | PSA 115 | `acclamation_or_heading` | `class_c_interpretive` | In Vulgata latina Psalm 115:1-10 -> ASV Psalm 116:10-19, should the opening acclamation in 115:1 and omitted closing acclamation in 115:10 be modeled as partial rules or kept as whole-verse Vulgate renumbering? |
| [`yvp-93-lsg/DEU-29`](../data/disputes/yvp-93-lsg/DEU-29.json) | `yvp-93-lsg` | DEU 29 | `clause_boundary` | `class_a_multi_witness` | In Louis Segond 1910 Deuteronomy 29:22-23, where verse 22 runs partway into Original 29:22 in both Platform 93 and eBible fraLSG, should we apply subverse split rules? |

## Open cross-edition policy disputes (1)

| Dispute | Target | Category | Policy class | Question |
|---|---|---|---|---|
| [`cross-edition/lsg-1910-ot-sync`](../data/disputes/cross-edition/lsg-1910-ot-sync.json) | `lsg-1910` | `edition_policy` | `class_c_interpretive` | Should curated profile lsg-1910 (25 rules) adopt the 34 verified OT chapter-shift rules present in yvp-93-lsg (59 rules), given that eBible fraLSG and Platform 93 share matching chapter counts and verse boundaries across all 13 chapters checked? |

## Open base-scheme scholarly and invariant disputes (37 clusters, 659 findings)

| Dispute | Scheme | Book | Findings | Breakdown | Sample ref |
|---|---|---|---:|---|---|
| [`vul/DAG-invariants`](../data/disputes/vul/DAG-invariants.json) | `vul` | `DAG` | 256 | 249 round-trip and 7 target-order | `DAG 12:12-13:1` |
| [`vul/1ES-invariants`](../data/disputes/vul/1ES-invariants.json) | `vul` | `1ES` | 59 | 54 round-trip and 5 target-order | `1ES 1:14` |
| [`rso/ESG-invariants`](../data/disputes/rso/ESG-invariants.json) | `rso` | `ESG` | 50 | 42 round-trip and 8 target-order | `ESG 5:12` |
| [`ethiopian_custom/JER-invariants`](../data/disputes/ethiopian_custom/JER-invariants.json) | `ethiopian_custom` | `JER` | 46 | 16 round-trip and 30 target-order | `JER 25:13-15` |
| [`lxx/JER-invariants`](../data/disputes/lxx/JER-invariants.json) | `lxx` | `JER` | 46 | 16 round-trip and 30 target-order | `JER 25:13-15` |
| [`rso/PSA-invariants`](../data/disputes/rso/PSA-invariants.json) | `rso` | `PSA` | 29 | 24 round-trip and 5 target-order | `PSA 88:53-89:2` |
| [`vul/PSA-invariants`](../data/disputes/vul/PSA-invariants.json) | `vul` | `PSA` | 22 | 16 round-trip and 6 target-order (+1 child profile) | `PSA 10:2` |
| [`lxx/EXO-invariants`](../data/disputes/lxx/EXO-invariants.json) | `lxx` | `EXO` | 13 | 13 target-order | `EXO 20:13-15` |
| [`vul/DAN-invariants`](../data/disputes/vul/DAN-invariants.json) | `vul` | `DAN` | 13 | 7 round-trip and 6 target-order | `DAN 12:13-13:2` |
| [`rso/2ES-invariants`](../data/disputes/rso/2ES-invariants.json) | `rso` | `2ES` | 12 | 5 round-trip and 7 target-order | `2ES 10:1-60` |
| [`ethiopian_custom/ESG-invariants`](../data/disputes/ethiopian_custom/ESG-invariants.json) | `ethiopian_custom` | `ESG` | 11 | 11 round-trip | `ESG 10:3-5` |
| [`lxx/ESG-invariants`](../data/disputes/lxx/ESG-invariants.json) | `lxx` | `ESG` | 11 | 11 round-trip | `ESG 10:3-5` |
| [`ethiopian_custom/DAN-invariants`](../data/disputes/ethiopian_custom/DAN-invariants.json) | `ethiopian_custom` | `DAN` | 9 | 2 round-trip and 7 target-order | `DAN 1:21-23` |
| [`ethiopian_custom/PSA-invariants`](../data/disputes/ethiopian_custom/PSA-invariants.json) | `ethiopian_custom` | `PSA` | 9 | 3 round-trip and 6 target-order | `PSA 114:8-115:1` |
| [`lxx/EZR-invariants`](../data/disputes/lxx/EZR-invariants.json) | `lxx` | `EZR` | 8 | 8 target-order | `EZR 14:1-23` |
| [`ethiopian_custom/DAG-invariants`](../data/disputes/ethiopian_custom/DAG-invariants.json) | `ethiopian_custom` | `DAG` | 7 | 7 target-order | `DAG 3:1-97` |
| [`eng/ESG-invariants`](../data/disputes/eng/ESG-invariants.json) | `eng` | `ESG` | 6 | 2 round-trip and 4 target-order | `ESG 5:12` |
| [`ethiopian_custom/EXO-invariants`](../data/disputes/ethiopian_custom/EXO-invariants.json) | `ethiopian_custom` | `EXO` | 5 | 5 target-order | `EXO 21:15-17` |
| [`rso/2CH-invariants`](../data/disputes/rso/2CH-invariants.json) | `rso` | `2CH` | 5 | 5 round-trip | `2CH 37:12` |
| [`ethiopian_custom/S3Y-invariants`](../data/disputes/ethiopian_custom/S3Y-invariants.json) | `ethiopian_custom` | `S3Y` | 4 | 4 target-order | `S3Y 1:31-33` |
| [`lxx/1KI-invariants`](../data/disputes/lxx/1KI-invariants.json) | `lxx` | `1KI` | 4 | 2 round-trip and 2 target-order | `1KI 20:29-21:2` |
| [`lxx/DEU-invariants`](../data/disputes/lxx/DEU-invariants.json) | `lxx` | `DEU` | 4 | 4 target-order | `DEU 5:16-18` |
| [`vul/ISA-invariants`](../data/disputes/vul/ISA-invariants.json) | `vul` | `ISA` | 4 | 4 round-trip | `ISA 64:1` |
| [`rso/DAN-invariants`](../data/disputes/rso/DAN-invariants.json) | `rso` | `DAN` | 3 | 3 target-order | `DAN 3:34-100` |
| [`rso/EZA-invariants`](../data/disputes/rso/EZA-invariants.json) | `rso` | `EZA` | 3 | 3 round-trip | `EZA 8:59` |
| [`vul/WIS-invariants`](../data/disputes/vul/WIS-invariants.json) | `vul` | `WIS` | 3 | 1 round-trip and 2 target-order | `WIS 5:23-6:1` |
| [`eng/LJE-invariants`](../data/disputes/eng/LJE-invariants.json) | `eng` | `LJE` | 2 | 2 round-trip | `LJE 1:72-73` |
| [`ethiopian_custom/SUS-invariants`](../data/disputes/ethiopian_custom/SUS-invariants.json) | `ethiopian_custom` | `SUS` | 2 | 2 target-order | `SUS 1:62-64` |
| [`lxx/2ES-invariants`](../data/disputes/lxx/2ES-invariants.json) | `lxx` | `2ES` | 2 | 2 target-order | `2ES 14:47-15:1` |
| [`rsc/ROM-invariants`](../data/disputes/rsc/ROM-invariants.json) | `rsc` | `ROM` | 2 | 2 target-order (+4 child profiles) | `ROM 14:25-15:1` |
| [`rso/MAN-invariants`](../data/disputes/rso/MAN-invariants.json) | `rso` | `MAN` | 2 | 2 target-order | `MAN 1:14-15` |
| [`rso/ROM-invariants`](../data/disputes/rso/ROM-invariants.json) | `rso` | `ROM` | 2 | 2 target-order | `ROM 14:25-15:1` |
| [`eng/JON-invariants`](../data/disputes/eng/JON-invariants.json) | `eng` | `JON` | 1 | 1 round-trip | `JON 1:17` |
| [`eng/SUS-invariants`](../data/disputes/eng/SUS-invariants.json) | `eng` | `SUS` | 1 | 1 target-order | `SUS 1:62-64` |
| [`vul/EXO-invariants`](../data/disputes/vul/EXO-invariants.json) | `vul` | `EXO` | 1 | 1 target-order | `EXO 40:14-16` |
| [`vul/JOS-invariants`](../data/disputes/vul/JOS-invariants.json) | `vul` | `JOS` | 1 | 1 target-order | `JOS 21:38-40` |
| [`vul/MIC-invariants`](../data/disputes/vul/MIC-invariants.json) | `vul` | `MIC` | 1 | 1 round-trip | `MIC 5:10-12` |

## Closed disputes (15)

| Dispute | Status | Accepted alternative | Actor | Evidence tier | Resolved on | History events |
|---|---|---|---|---|---|---:|
| [`rsc/ISA-invariants`](../data/disputes/rsc/ISA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rsc/NEH-invariants`](../data/disputes/rsc/NEH-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rso/ISA-invariants`](../data/disputes/rso/ISA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rso/NEH-invariants`](../data/disputes/rso/NEH-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/1MA-invariants`](../data/disputes/vul/1MA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/2MA-invariants`](../data/disputes/vul/2MA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/AMO-invariants`](../data/disputes/vul/AMO-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/HOS-invariants`](../data/disputes/vul/HOS-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/JDG-invariants`](../data/disputes/vul/JDG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/JHN-invariants`](../data/disputes/vul/JHN-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/JOB-invariants`](../data/disputes/vul/JOB-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/NEH-invariants`](../data/disputes/vul/NEH-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/NUM-invariants`](../data/disputes/vul/NUM-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/SNG-invariants`](../data/disputes/vul/SNG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`yvp-93-lsg/NEH-10`](../data/disputes/yvp-93-lsg/NEH-10.json) | `resolved` | `subverse_split_neh10` | `human:bdhyv` | `witness_verified` | 2026-12-01 | 2 |
