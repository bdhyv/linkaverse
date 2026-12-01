# Roadmap

This is a multi-phase open-source project. Each phase ships a usable artifact rather than waiting for the final state.

## Phase 0: Problem definition and specification (in progress)
- [x] Problem taxonomy (`docs/problem-statement.md`) and prior-art survey (`docs/prior-art.md`)
- [x] Three-layer architecture (`docs/architecture.md`)
- [x] Draft JSON Schemas (`spec/schemas/`)
- [x] Starter language-agnostic conformance vectors (`conformance/v1/canonical-edge-cases.json`)
- [ ] Formalize the Linkaverse URI / portable verse-link envelope spec (`spec/link-format.md`)

## Phase 1: Upstream data ingestion and mathematical audit
- [x] Build zero-dependency upstream auditor (`tools/audit_upstream.py`)
- [x] Publish first audit of all seven Copenhagen Alliance standard schemes (`docs/audits/copenhagen-alliance-audit.md`)
- [ ] Build STEPBible TVTMS parser and cross-audit TVTMS against Copenhagen Alliance mappings
- [ ] Publish curated patch layer fixing verified upstream bugs (uneven ranges, dropped verses like `PSA 51:1`, missing NT rules like `2CO 13`) with traceable citations for every fix
- [ ] Compile verified canonical scheme builds (`data/compiled/schemes/`)

## Phase 2: Reference resolver and full conformance suite
- [ ] Implement reference parser and normalizer (USFM, OSIS, human strings, verse 0, sub-verses, cross-chapter ranges)
- [ ] Implement multi-hop resolver with range-hull semantics and typed `ResolutionResult` output
- [ ] Expand `conformance/v1/` to 200+ vectors covering all nine divergence classes and round-trip invariants
- [ ] Ship Python reference package (`linkaverse`) and CLI (`linkaverse map`, `linkaverse diff`, `linkaverse audit`)

## Phase 3: Versification sniffer, swarm verification, and open translation profile registry
- [ ] Implement structural sniffer accepting USFM, USX, or simple chapter/verse count JSON
- [ ] Build the swarm verification harness (`tools/swarm/`) per `docs/swarm-verification.md` (deterministic pre-filter, text-grounded dual-model worker contract, deterministic adjudicator, and dispute queue)
- [ ] Generate and verify initial open translation profiles from public-domain and CC-licensed corpora (eBible.org, Open Scriptures, Berean Standard Bible, World English Bible, KJV, ASV, Vulgate, LXX, Russian Synodal)
- [ ] Curate copyright-free structural profiles for major modern editions (NIV, ESV, NLT, CSB, NRSV, Reina-Valera, Luther, Louis Segond) using only verse counts, omissions, and bridges (never LLM text ingestion on copyrighted editions)
- [ ] Automate profile validation and fingerprint indexing in CI

## Phase 4: Multi-language SDKs
- [ ] TypeScript / JavaScript package (`@linkaverse/core`, zero runtime deps, browser and edge compatible) passing 100% of `conformance/v1/`
- [ ] Rust crate (`linkaverse`, with WASM target) passing 100% of `conformance/v1/`
- [ ] Swift package and Kotlin/JVM library for native mobile apps passing 100% of `conformance/v1/`
- [ ] Compact packed data bundle (<50 KB gzipped) for client-side SDKs

## Phase 5: Alignment-backed verification and interactive explorer
- [ ] Cross-verify contested mappings and sub-verse boundaries against open word/verse alignment corpora (Macula Hebrew/Greek, BSB translation tables, Clear-Bible Alignments, TAHOT)
- [ ] Build static web explorer ("Linkaverse Atlas"): paste any reference, map between any two schemes or translations, inspect hops, view book-level divergence heatmaps, and test custom `.vrs`/USFM uploads in the browser
- [ ] Publish community contribution workflow for submitting new translation profiles and resolving scholarly edge cases
