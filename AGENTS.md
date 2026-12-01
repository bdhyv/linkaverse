# Agent guide for Linkaverse

This repository is designed for collaborative work by humans and autonomous coding or verification agents. Follow these rules before editing files, generating mappings, or opening pull requests.

## Mission

Build an audited, open-source versification graph, copyright-free translation profile registry, and multi-language resolver so any Bible reference in any edition can link accurately to its counterpart in any other edition.

## Non-negotiable rules

1. **Zero copyrighted Scripture text.** Never commit copyrighted Bible text into this repo, tests, fixtures, or audit logs. Never feed copyrighted Bible text into an LLM without explicit permission from the copyright holder.
   - Text-grounded LLM verification may run **only** on public-domain or open-licensed texts (for example, eBible.org CC-BY / CC-BY-SA / PD releases, BSB, WEB, KJV, ASV, OSHB/WLC, SBLGNT, Rahlfs LXX, Clementine Vulgate, Russian Synodal 1876, Reina-Valera 1909, Luther 1912, Louis Segond 1910).
   - For copyrighted editions (for example, NIV, ESV, NLT, CSB), commit **structural metadata only** (chapter max verse counts, omission coordinates, verse bridges, and scheme-delta overrides).
2. **Never trust model memory for verse numbers.** LLMs hallucinate verse offsets when asked from memory. Every text-based mapping claim must come from inspecting actual aligned source and target chapter text from an open corpus, or from citing a verifiable upstream standard (Copenhagen Alliance, Paratext `.vrs`, STEPBible TVTMS, Macula/TAHOT).
3. **Every mapping carries provenance and a confidence tier.** Do not silently overwrite upstream data. Put fixes in structured patch files with source citations and a verification tier:
   - `tier_0_mechanical`: Proven from structure plus unanimous upstream agreement.
   - `tier_1_llm_verified`: Agreed upon by at least two independent text-grounded agent runs on open-licensed text and verified by deterministic coverage checks.
   - `tier_2_alignment_backed`: Confirmed by word-level original-language alignment data (Macula, TAHOT, BSB tables, Clear-Bible Alignments).
   - `tier_3_scholar_reviewed`: Confirmed by human scholarly review or TVTMS with citation.
4. **Deterministic gates are authoritative.** An agent's mapping output is only a proposal until deterministic validators verify:
   - Valid JSON Schema conformance (`spec/schemas/`).
   - Zero out-of-bounds source or target coordinates.
   - Explicit relation types for every non-1:1 rule (`split`, `merge`, `partial`, `cross_book`).
   - Full chapter coverage (no silently dropped verses).
   - Clean round-trip behavior on bijective rules.
   - Passing `conformance/v1/` test vectors.

## Avoiding merge conflicts in parallel swarms

Keep work sharded into atomic files so many agents can run simultaneously:

- **One file per translation profile:** `registry/profiles/<profile-id>.json`
- **One file per scheme patch set:** `data/patches/<scheme-id>/<book-or-topic>.json`
- **One file per verification dispute:** `data/disputes/<scheme-or-profile>/<book>-<chapter>.json`
- **One file per conformance category:** `conformance/v1/<category>.json`

Never combine unrelated translation profiles or unrelated scheme patches into a single monolithic file or commit.

## High-value tasks agents can pick up now

Check [`docs/roadmap.md`](docs/roadmap.md) and [`docs/audits/copenhagen-alliance-audit.md`](docs/audits/copenhagen-alliance-audit.md) for concrete work:

1. **TVTMS parser and cross-auditor (`tools/audit_tvtms.py`).** Parse STEPBible's TVTMS file, normalize references to USFM codes, and diff it against the seven Copenhagen Alliance schemes.
2. **Curated patch layer (`data/patches/`).** Author cited patches for verified upstream defects (starting with `vul` uneven ranges, `eng` two-verse Psalm superscriptions `PSA 51/52/54/60`, `eng` missing `2CO 13` / `ACT 19` / `NUM 25` mappings, `org` `S3Y -> DAG`, and `lxx` duplicate `DAG 4-5` rules).
3. **Canonical scheme compiler (`tools/compile_schemes.py`).** Apply patches to upstream JSON, enforce all six invariants in [`docs/architecture.md`](docs/architecture.md), and emit compiled schemes conforming to `spec/schemas/versification-scheme.schema.json`.
4. **Reference resolver (`packages/python/linkaverse/` and `packages/ts/`).** Implement reference parsing, multi-hop graph composition, range-hull mapping, and a runner for `conformance/v1/*.json`.
5. **Swarm verification harness (`tools/swarm/`).** Implement the deterministic chapter pre-filter, text-grounded alignment prompt runner, dual-model consensus adjudicator, and coverage validator described in [`docs/swarm-verification.md`](docs/swarm-verification.md).
6. **Open-corpus translation profiles (`registry/profiles/`).** Run the sniffer and verifier against public-domain and CC-licensed USFM/USX Bibles to populate initial profiles.

## Before you commit

1. Run JSON syntax and schema checks on all modified JSON files.
2. Run any relevant auditor or test suite (for example, `python3 tools/audit_upstream.py`).
3. Confirm no copyrighted Scripture text, API keys, or local cache files (`.cache/`, `data/raw/`) are staged.
4. Use conventional commit messages (`feat`, `fix`, `docs`, `data`, `test`, `chore`) with one clear concern per commit.
