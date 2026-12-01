# Roadmap

This is a multi-phase open-source project. Each phase ships a usable artifact rather than waiting for the final state.

## Phase 0: Problem definition and specification (in progress)
- [x] Problem taxonomy (`docs/problem-statement.md`) and prior-art survey (`docs/prior-art.md`)
- [x] Three-layer architecture (`docs/architecture.md`)
- [x] Draft JSON Schemas (`spec/schemas/`)
- [x] Starter language-agnostic conformance vectors (`conformance/v1/canonical-edge-cases.json`)
- [x] Formalize the Linkaverse URI / portable verse-link envelope spec (`spec/link-format.md`)

## Phase 1: Upstream data ingestion and mathematical audit
- [x] Build zero-dependency upstream auditor (`tools/audit_upstream.py`)
- [x] Publish first audit of all seven Copenhagen Alliance standard schemes (`docs/audits/copenhagen-alliance-audit.md`)
- [x] Build STEPBible TVTMS parser and cross-audit TVTMS against Copenhagen Alliance mappings (`tools/audit_tvtms.py`, `docs/audits/tvtms-cross-audit.md`)
- [x] Establish curated patch layer (`data/patches/`) fixing initial verified upstream bugs (`vul` uneven ranges/Jonah, `eng` two-verse Psalm superscriptions, `2CO 13`, `ACT 19`, `NUM 25-26`)
- [x] Compile canonical scheme builds (`tools/compile_schemes.py` -> `data/compiled/schemes/`)
- [ ] Complete curated patches for remaining `lxx`, `rso`, `rsc`, `org`, and `ethiopian_custom` defects (see `work/OPEN_TASKS.md` Track A)

## Phase 2: Reference resolver and full conformance suite
- [x] Implement reference parser and normalizer (`packages/python/linkaverse/ref.py`: USFM coordinates, verse 0, sub-verses, same-chapter and cross-chapter ranges)
- [x] Implement multi-hop resolver with typed `ResolutionResult` output (`packages/python/linkaverse/resolver.py`)
- [x] Ship zero-dependency Python reference package and CLI (`packages/python/linkaverse/`) passing starter `conformance/v1/` vectors
- [x] Add repository gatekeeper (`tools/validate_repo.py`) and GitHub Actions CI (`.github/workflows/ci.yml`)
- [ ] Expand `conformance/v1/` to 200+ vectors covering all nine divergence classes and round-trip invariants (82 vectors passing across Python and TypeScript; see `work/OPEN_TASKS.md` Track C)

## Phase 3: Versification sniffer, swarm verification, and open translation profile registry
- [x] Ship deterministic swarm pre-filter (`tools/swarm/prefilter.py`) and dual-worker consensus adjudicator (`tools/swarm/adjudicate.py`)
- [x] Seed copyright-free translation profile registry (123 live YouVersion Platform profiles + `kjv-1769`, `niv-2011`, clustered into 71 SHA-256 structural fingerprints in `docs/audits/yvp-fingerprint-clusters.md`)
- [x] Implement structural sniffer accepting USFM, USX, or simple chapter/verse count JSON (`tools/extract_structure.py` + `tools/sniff.py`, `work/OPEN_TASKS.md` D3-D4)
- [ ] Run end-to-end swarm pilot against public-domain corpora (`work/OPEN_TASKS.md` D5)
- [ ] Expand open translation profiles across all 1,479 YouVersion Platform Bibles and public-domain editions (`work/OPEN_TASKS.md` Tracks Y & B)

## Phase 4: Multi-language SDKs
- [x] TypeScript / JavaScript package (`@linkaverse/core`, zero runtime deps, Node 22+ native TS) passing 100% of `conformance/v1/` (82/82 vectors)
- [ ] Rust crate (`linkaverse`, with WASM target) passing 100% of `conformance/v1/`
- [ ] Swift package and Kotlin/JVM library for native mobile apps passing 100% of `conformance/v1/`
- [x] Compact packed data bundle (<50 KB gzipped) for client-side SDKs (`tools/build_bundle.py` -> `web/bundle.json`, 32.1 KB gzipped for 7 schemes + 154 profiles)

## Phase 5: Alignment-backed verification and interactive explorer
- [ ] Cross-verify contested mappings and sub-verse boundaries against open word/verse alignment corpora (Macula Hebrew/Greek, BSB translation tables, Clear-Bible Alignments, TAHOT)
- [x] Build static web explorer ("Linkaverse Atlas", `web/index.html` + `web/engine.js`): paste any reference or `linkaverse:v1` URI, map between any two schemes or profiles, inspect multi-hop traces, copy deep links, and filter all loaded profiles (100% conformant with `conformance/v1/`)
- [ ] Publish community contribution workflow for submitting new translation profiles and resolving scholarly edge cases
