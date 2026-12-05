# Agent guide for Linkaverse

This repository is designed for collaborative work by humans and autonomous coding or verification agents. Follow these rules before editing files, generating mappings, or opening pull requests.

## Mission

Build an audited, open-source versification graph, copyright-free translation profile registry, and multi-language resolver so any Bible reference in any edition can link accurately to its counterpart in any other edition.

## Non-negotiable rules

1. **Zero Scripture text committed to this repo.** Never commit Bible text into this repository (not in profiles, patches, tests, fixtures, or audit logs). Committed files store structural metadata only: book lists, chapter max verse counts, omission coordinates, verse bridges, mapping rules, and provenance notes.
   - **LLM verse-block comparison policy.** YouVersion has clearance to use LLMs to compare blocks of verses across YouVersion Platform translations (`https://api.youversion.com/v1/bibles/...`) to derive and verify structural versification mappings. The goal is structural alignment only, never model training, text scraping/redistribution, or generating end-user commentary. Keep fetched verse blocks strictly inside the gitignored `.cache/` directory and discard them after producing the verified structural diff.
   - Open-licensed corpora (eBible.org, BSB, WEB, KJV, ASV, OSHB/WLC, SBLGNT, Rahlfs LXX, Clementine Vulgate, Russian Synodal 1876, Luther 1912, Reina-Valera 1909, Louis Segond 1910) are also supported for local comparison.
   - Never hardcode a `YVP_APP_KEY` in the repo; read it from the environment.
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
5. **Honest abstention (`unmapped`) beats a bad mapping.** Returning `status: "unmapped"` with empty `targets` is an authoritative, first-class decision whenever two traditions reflect genuinely divergent ancient textual recensions, an edition chapter-count delta lacks primary witness verification, or a pass-through would land outside target chapter bounds. Never guess or extrapolate a mapping solely to inflate mapped coverage. See [`docs/abstention-policy.md`](docs/abstention-policy.md) and `abstentionPolicy` in `spec/dispute-policy.json`.

## Avoiding merge conflicts in parallel swarms

Keep work sharded into atomic files so many agents can run simultaneously:

- **One file per translation profile:** `registry/profiles/<profile-id>.json`
- **One file per scheme patch set:** `data/patches/<scheme-id>/<book-or-topic>.json`
- **One file per verification dispute:** `data/disputes/<scheme-or-profile>/<topic>.json` (conforming to `spec/schemas/dispute.schema.json`, governed by `spec/dispute-policy.json`, indexed in `docs/DISPUTES.md`, with an append-only `history[]` audit log)
- **One file per conformance category:** `conformance/v1/<category>.json`

Never combine unrelated translation profiles or unrelated scheme patches into a single monolithic file or commit.

## High-value tasks agents can pick up now

See [`work/OPEN_TASKS.md`](work/OPEN_TASKS.md) for the live checklist of atomic, parallel-safe tasks across five tracks:
- **Track Y (priority):** YouVersion Platform catalog swarm across all 1,479 Bibles (`data/yvp/catalog.json`, `tools/yvp/`, `registry/profiles/`).
- **Track A:** Curated upstream scheme patches (`data/patches/`).
- **Track B:** Copyright-free translation profiles (`registry/profiles/`).
- **Track C:** Conformance suite expansion (`conformance/v1/`).
- **Track D:** Multi-language resolvers (TypeScript, Rust, Swift, Kotlin), USFM/USX structural extractor, sniffer, and swarm pilot runner.

## Before you commit

1. If you added or edited files under `data/patches/`, recompile canonical schemes:
   ```bash
   python3 tools/compile_schemes.py
   ```
2. If you added, updated, or resolved any file under `data/disputes/`, regenerate the dispute index and verify append-only history:
   ```bash
   python3 tools/disputes.py render
   python3 tools/disputes.py check
   ```
3. Run the repository gatekeeper (validates JSON, disputes registry, enforces the zero-Scripture-text rule, runs unit tests, and checks `conformance/v1/`):
   ```bash
   python3 tools/validate_repo.py
   ```
4. Confirm no copyrighted Scripture text, API keys, or local cache files (`.cache/`, `data/raw/`) are staged.
5. Use conventional commit messages (`feat`, `fix`, `docs`, `data`, `test`, `chore`) with one clear concern per commit.
