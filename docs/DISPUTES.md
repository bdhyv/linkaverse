# Scholarly disputes registry

Generated deterministically from `data/disputes/*/*.json` by `python3 tools/disputes.py render`. Do not edit by hand.

Total disputes: **62** (**2 open**: edition chapters: 1, cross-edition policy: 1, base-scheme clusters: 0; **60 closed**).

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

## Open edition-chapter disputes (1)

| Dispute | Edition | Ref | Category | Policy class | Question |
|---|---|---|---|---|---|
| [`yvp-2692-nasb2020/REV-13`](../data/disputes/yvp-2692-nasb2020/REV-13.json) | `yvp-2692-nasb2020` | REV 13 | `clause_boundary` | `class_a_multi_witness` | How should the NASB 2020 REV 13:1 alignment to BSB REV 12:17b and REV 13:1 be classified when the workers agree on coordinates but disagree on partial versus split? |

## Open cross-edition policy disputes (1)

| Dispute | Target | Category | Policy class | Question |
|---|---|---|---|---|
| [`cross-edition/nt-critical-text-bridges`](../data/disputes/cross-edition/nt-critical-text-bridges.json) | `yvp-* profile bridges over NT critical-text verses` | `edition_policy` | `class_c_interpretive` | When an edition prints a verse bridge whose second or later verse is one of the classic NT critical-text verses (such as MRK 9:43-44) but the block has content only for the first verse, should a link to the variant verse resolve `merged` to the printed bridge, as profile `bridges` make it do today, or `absent_textual_variant` with the bridge as `fallbackAnchor`, as omission profiles such as yvp-116-nlt do? |

## Open base-scheme scholarly and invariant disputes (0 clusters, 0 findings)

None.

## Closed disputes (60)

| Dispute | Status | Accepted alternative | Actor | Evidence tier | Resolved on | History events |
|---|---|---|---|---|---|---:|
| [`cross-edition/lsg-1910-ot-sync`](../data/disputes/cross-edition/lsg-1910-ot-sync.json) | `resolved` | `sync_verified_ot_rules` | `agent:Claude Opus 5.5 (Claude Code), ruling delegated by repository owner bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`eng/ESG-invariants`](../data/disputes/eng/ESG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`eng/JON-invariants`](../data/disputes/eng/JON-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`eng/LJE-invariants`](../data/disputes/eng/LJE-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`eng/SUS-invariants`](../data/disputes/eng/SUS-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`ethiopian_custom/DAG-invariants`](../data/disputes/ethiopian_custom/DAG-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 4 |
| [`ethiopian_custom/DAN-invariants`](../data/disputes/ethiopian_custom/DAN-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`ethiopian_custom/ESG-invariants`](../data/disputes/ethiopian_custom/ESG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`ethiopian_custom/EXO-invariants`](../data/disputes/ethiopian_custom/EXO-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 2 |
| [`ethiopian_custom/JER-invariants`](../data/disputes/ethiopian_custom/JER-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `alignment_backed` | 2026-12-02 | 3 |
| [`ethiopian_custom/PSA-invariants`](../data/disputes/ethiopian_custom/PSA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `alignment_backed` | 2026-12-04 | 3 |
| [`ethiopian_custom/S3Y-invariants`](../data/disputes/ethiopian_custom/S3Y-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 4 |
| [`ethiopian_custom/SUS-invariants`](../data/disputes/ethiopian_custom/SUS-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`lxx/1KI-invariants`](../data/disputes/lxx/1KI-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 2 |
| [`lxx/2ES-invariants`](../data/disputes/lxx/2ES-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `alignment_backed` | 2026-12-04 | 4 |
| [`lxx/DEU-invariants`](../data/disputes/lxx/DEU-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 2 |
| [`lxx/ESG-invariants`](../data/disputes/lxx/ESG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`lxx/EXO-invariants`](../data/disputes/lxx/EXO-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 2 |
| [`lxx/EZR-invariants`](../data/disputes/lxx/EZR-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `alignment_backed` | 2026-12-02 | 2 |
| [`lxx/JER-invariants`](../data/disputes/lxx/JER-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `alignment_backed` | 2026-12-02 | 3 |
| [`rsc/ISA-invariants`](../data/disputes/rsc/ISA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rsc/NEH-invariants`](../data/disputes/rsc/NEH-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rsc/ROM-invariants`](../data/disputes/rsc/ROM-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 2 |
| [`rso/2CH-invariants`](../data/disputes/rso/2CH-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rso/2ES-invariants`](../data/disputes/rso/2ES-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `alignment_backed` | 2026-12-04 | 4 |
| [`rso/DAN-invariants`](../data/disputes/rso/DAN-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 2 |
| [`rso/ESG-invariants`](../data/disputes/rso/ESG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`rso/EZA-invariants`](../data/disputes/rso/EZA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`rso/ISA-invariants`](../data/disputes/rso/ISA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rso/MAN-invariants`](../data/disputes/rso/MAN-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rso/NEH-invariants`](../data/disputes/rso/NEH-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rso/PSA-invariants`](../data/disputes/rso/PSA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`rso/ROM-invariants`](../data/disputes/rso/ROM-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 2 |
| [`vul/1ES-invariants`](../data/disputes/vul/1ES-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`vul/1MA-invariants`](../data/disputes/vul/1MA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/2MA-invariants`](../data/disputes/vul/2MA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/AMO-invariants`](../data/disputes/vul/AMO-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/DAG-invariants`](../data/disputes/vul/DAG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 3 |
| [`vul/DAN-invariants`](../data/disputes/vul/DAN-invariants.json) | `wontfix_intentional` | `wontfix_intentional_witness_order` | `human:bdhyv` | `scholar_reviewed` | 2026-12-02 | 4 |
| [`vul/EXO-invariants`](../data/disputes/vul/EXO-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/HOS-invariants`](../data/disputes/vul/HOS-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/ISA-invariants`](../data/disputes/vul/ISA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/JDG-invariants`](../data/disputes/vul/JDG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/JHN-invariants`](../data/disputes/vul/JHN-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/JOB-invariants`](../data/disputes/vul/JOB-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/JOS-invariants`](../data/disputes/vul/JOS-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`vul/MIC-invariants`](../data/disputes/vul/MIC-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/NEH-invariants`](../data/disputes/vul/NEH-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/NUM-invariants`](../data/disputes/vul/NUM-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/PSA-invariants`](../data/disputes/vul/PSA-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `alignment_backed` | 2026-12-02 | 4 |
| [`vul/SNG-invariants`](../data/disputes/vul/SNG-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`vul/WIS-invariants`](../data/disputes/vul/WIS-invariants.json) | `resolved` | `patch_upstream_scheme` | `human:bdhyv` | `witness_verified` | 2026-12-02 | 4 |
| [`yvp-131-ost/DEU-23`](../data/disputes/yvp-131-ost/DEU-23.json) | `resolved` | `subverse_split_deu23` | `agent:Claude Opus 5.5 (Claude Code), ruling delegated by repository owner bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`yvp-131-ost/GEN-32`](../data/disputes/yvp-131-ost/GEN-32.json) | `resolved` | `subverse_split_gen32` | `agent:Claude Opus 5.5 (Claude Code), ruling delegated by repository owner bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`yvp-131-ost/LEV-6`](../data/disputes/yvp-131-ost/LEV-6.json) | `resolved` | `subverse_split_lev6` | `agent:Claude Opus 5.5 (Claude Code), ruling delegated by repository owner bdhyv` | `witness_verified` | 2026-12-02 | 3 |
| [`yvp-42-cpdv/PSA-115`](../data/disputes/yvp-42-cpdv/PSA-115.json) | `resolved` | `whole_verse_renumber` | `human:bdhyv` | `scholar_reviewed` | 2026-12-04 | 3 |
| [`yvp-42-cpdv/PSA-147`](../data/disputes/yvp-42-cpdv/PSA-147.json) | `resolved` | `whole_verse_renumber` | `human:bdhyv` | `scholar_reviewed` | 2026-12-04 | 3 |
| [`yvp-823-vulg/PSA-115`](../data/disputes/yvp-823-vulg/PSA-115.json) | `resolved` | `whole_verse_renumber` | `human:bdhyv` | `scholar_reviewed` | 2026-12-04 | 3 |
| [`yvp-93-lsg/DEU-29`](../data/disputes/yvp-93-lsg/DEU-29.json) | `resolved` | `subverse_split_deu29` | `agent:Claude Opus 5.5 (Claude Code), ruling delegated by repository owner bdhyv` | `witness_verified` | 2026-12-02 | 2 |
| [`yvp-93-lsg/NEH-10`](../data/disputes/yvp-93-lsg/NEH-10.json) | `resolved` | `subverse_split_neh10` | `human:bdhyv` | `witness_verified` | 2026-12-01 | 2 |
