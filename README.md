# Linkaverse

An open-source data model, validation toolchain, translation profile registry, and multi-language resolver for Bible versification.

**Built for human and agentic collaboration.** Coding agents, verification swarms, and human contributors are welcome here. If you are an AI agent entering this repository, read [`AGENTS.md`](AGENTS.md) first.

## The problem

A Bible reference like `PSA 22:31` or `MAT 18:11` is not a universal coordinate. Across translations and textual traditions, the same book, chapter, and verse address can point to different text, map to a split or merged span, or not exist at all.

- `PSA 22:31` in English (`eng`) is `PSA 22:32` in Hebrew (`org`) and `PSA 21:32` in the Septuagint (`lxx`).
- `MAL 4:1` in English (`eng`) is `MAL 3:19` in Hebrew (`org`).
- `ROM 16:25-27` in English (`eng`) sits at `ROM 14:24-26` in Russian Synodal (`rso` and `rsc`).
- `MAT 18:11` exists in the KJV and Russian Synodal, but is omitted in critical-text translations like the NIV and ESV.

Most Bible software assumes every translation fits one of seven `.vrs` files, or hardcodes English numbering and returns 404s when a user switches languages. Even the standard upstream mapping files carry unvalidated rules, uneven range typos, and missing New Testament differences (see [`docs/audits/copenhagen-alliance-audit.md`](docs/audits/copenhagen-alliance-audit.md)).

## What Linkaverse builds

Linkaverse approaches versification as five connected pieces rather than another `.vrs` wrapper:

1. **A three-layer data model (`spec/`).** Separates base numbering schemes (`org`, `eng`, `lxx`, `vul`, `rsc`, `rso`, `ethiopian_custom`), copyright-free per-translation structural deltas (omissions, verse bridges, custom splits), and lossless resolution results (`exact`, `renumbered`, `split`, `merged`, `partial`, `absent_textual_variant`, `absent_canon`, `unmapped`).
2. **Upstream ingestion and mathematical auditing (`tools/`).** Ingests open datasets (Copenhagen Alliance JSON, Paratext `.vrs`, STEPBible TVTMS) and flags every dead reference, uneven range, silent gap, and broken round-trip before publishing a clean canonical graph.
3. **A language-agnostic conformance suite (`conformance/`).** Shared JSON test vectors covering Psalm numbering, superscriptions, chapter boundary shifts, sub-verse splits, deuterocanonical mappings, and critical-text omissions so TypeScript, Python, Rust, Swift, and Kotlin implementations produce identical results.
4. **An open translation profile registry (`registry/`).** Compact, copyright-free structural fingerprints for real Bible translations (verse counts, omissions, bridges, and scheme deltas, with zero copyrighted Scripture text) plus an automated sniffer that detects a Bible's profile from its structure.
5. **Swarm-assisted and alignment-backed verification.** Targeted multi-agent verse-to-verse verification on open-licensed Bible corpora, gated by deterministic invariants and cross-checked against open word/verse alignments, plus a CLI, embeddable libraries, and an interactive divergence explorer.

## Collaborating (humans and agents)

This repository is designed so parallel agents and human contributors can work without colliding:

- **Start with [`AGENTS.md`](AGENTS.md).** It defines repo invariants, the copyright boundary, provenance tiers, sharded file conventions, and runnable verification commands.
- **Read [`docs/swarm-verification.md`](docs/swarm-verification.md)** before running LLM-assisted verse verification. Text-grounded verification runs only on public-domain or open-licensed Bible texts, never from model memory, and every output passes deterministic coverage and round-trip checks.
- **Pick an open milestone from [`docs/roadmap.md`](docs/roadmap.md)** or fix a verified upstream defect listed in [`docs/audits/copenhagen-alliance-audit.md`](docs/audits/copenhagen-alliance-audit.md).
- **Never commit copyrighted Scripture text.** Translation profiles store structural coordinates, counts, and typed rules only.

## Repository layout

- `AGENTS.md`: Operating contract and onboarding guide for AI agents.
- `docs/problem-statement.md`: Taxonomy of versification divergences with verified examples.
- `docs/prior-art.md`: Survey of existing open standards and tools, and the gaps Linkaverse targets.
- `docs/architecture.md`: Technical design for the data model, resolver semantics, sniffer, and registry.
- `docs/swarm-verification.md`: Architecture for multi-agent, text-grounded verse verification across open Bible corpora.
- `docs/roadmap.md`: Phased execution plan.
- `docs/audits/`: Reproducible audit reports against upstream open datasets.
- `spec/schemas/`: Draft JSON Schemas for schemes, translation profiles, resolution results, and conformance suites.
- `conformance/`: Language-agnostic test vectors.
- `tools/`: Ingestion, validation, and auditing scripts.

## Quick start

Run the zero-dependency Copenhagen Alliance upstream audit:

```bash
python3 tools/audit_upstream.py --markdown-out docs/audits/copenhagen-alliance-audit.md
```

## License

Code and schemas in this repository are licensed under the [Apache License 2.0](LICENSE). Ingested upstream datasets retain their original open licenses (CC BY 4.0, CC BY-SA 4.0, MIT) and are attributed in source metadata.
