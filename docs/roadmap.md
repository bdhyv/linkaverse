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
- [x] Complete curated patches and audits for `lxx`, `rso`, `rsc`, `org`, and `ethiopian_custom` defects (see `work/OPEN_TASKS.md` Track A, A1–A6 complete)

## Phase 2: Reference resolver and full conformance suite
- [x] Implement reference parser and normalizer (`packages/python/linkaverse/ref.py`: USFM coordinates, verse 0, sub-verses, same-chapter and cross-chapter ranges)
- [x] Implement multi-hop resolver with typed `ResolutionResult` output (`packages/python/linkaverse/resolver.py`)
- [x] Ship zero-dependency Python reference package and CLI (`packages/python/linkaverse/`) passing `conformance/v1/` vectors
- [x] Add repository gatekeeper (`tools/validate_repo.py`) and GitHub Actions CI (`.github/workflows/ci.yml`)
- [x] Expand `conformance/v1/` beyond 200 vectors covering all nine divergence classes and round-trip invariants ([current coverage](../README.md#current-coverage))

## Phase 3: Versification sniffer, swarm verification, and open translation profile registry
- [x] Ship deterministic swarm pre-filter (`tools/swarm/prefilter.py`) and dual-worker consensus adjudicator (`tools/swarm/adjudicate.py`)
- [x] Seed the structural profile registry, including [public catalog fingerprint clusters](audits/yvp-fingerprint-clusters.md) and curated editions
- [x] Implement [offline structural import](structural-import.md) from USFM, USX or chapter/verse count JSON, with explicit choices for tied base schemes and guarded draft chapters
- [x] [Rehearse candidate windows](swarm-verification.md#plan-and-rehearse-comparison-batches) without fetching verses, and [reconcile index discrepancies](index-reconciliation.md) before assigning work
- [x] Ship end-to-end swarm pilot runner (`tools/swarm/run_pilot.py`, `work/OPEN_TASKS.md` D5) and live HTML-marker verifiers (`tools/yvp/verify_nt_boundaries.py`, `tools/yvp/verify_ot_hybrids.py`, `tools/yvp/probe_omissions_batch.py`, `tools/yvp/probe_terminal_bridges.py`)
- [x] Extract 100% of accessible indexed YouVersion Platform Bibles (1,475 / 1,479 catalog entries across 1,250+ languages; `work/OPEN_TASKS.md` Y5)
- [x] Harden YVP verse-range-to-verse-range accuracy, exhaustive divergent-coordinate invariants, cluster-weighted swarm triage, and compact client bundle encoding (`work/OPEN_TASKS.md` Track E, E1–E6 complete)

## Phase 4: Multi-language SDKs
- [x] TypeScript / JavaScript package (`@linkaverse/core`, zero runtime deps, Node 22+ native TS) passing `conformance/v1/`
- [x] Rust crate (`packages/rust/`, zero external deps) passing `conformance/v1/`
- [x] Swift package and Kotlin/JVM library for native mobile apps passing `conformance/v1/`
- [x] [Full and compact data bundles](compact-bundle.md) with deterministic freshness and lossless resolver-field checks (`python3 tools/check_bundle.py`)

## Phase 5: Alignment-backed verification and interactive explorer
- [ ] Cross-verify contested mappings and sub-verse boundaries against open word/verse alignment corpora (Macula Hebrew/Greek, BSB translation tables, Clear-Bible Alignments, TAHOT)
- [x] Build static web explorer ("Linkaverse Atlas", `web/index.html` + `web/engine.js`): paste any reference or `linkaverse:v1` URI, map between any two schemes or profiles, inspect multi-hop traces, copy deep links, and filter all loaded profiles (100% conformant with `conformance/v1/`)
- [x] Publish a [community contribution workflow](../CONTRIBUTING.md#proposing-an-edition-or-challenging-a-mapping) for submitting new translation profiles and resolving scholarly edge cases
