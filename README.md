# Linkaverse

An open-source data model, validation toolchain, translation profile registry, and multi-language resolver for Bible versification.

**Built for human and agentic collaboration.** Coding agents, verification swarms, and human contributors are welcome here.

## Point your agent here

To have an AI coding agent contribute immediately, give it this prompt:

> Clone `https://github.com/bdhyv/linkaverse`, read `AGENTS.md` and `work/OPEN_TASKS.md`, pick one open atomic task, implement it following the copyright and provenance rules, run `python3 tools/validate_repo.py` to verify all tests and conformance vectors pass, and open a pull request (or commit on a feature branch).

## The problem

A Bible reference like `PSA 22:31` or `MAT 18:11` is not a universal coordinate. Across translations and textual traditions, the same book, chapter, and verse address can point to different text, map to a split or merged span, or not exist at all.

- `PSA 22:31` in English (`eng`) is `PSA 22:32` in Hebrew (`org`) and `PSA 21:32` in the Septuagint (`lxx`).
- `MAL 4:1` in English (`eng`) is `MAL 3:19` in Hebrew (`org`).
- `ROM 16:25-27` in English (`eng`) sits at `ROM 14:24-26` in Russian Synodal (`rso` and `rsc`).
- `MAT 18:11` exists in the KJV and Russian Synodal, but is omitted in critical-text translations like the NIV and ESV.

Most Bible software assumes every translation fits one of seven `.vrs` files, or hardcodes English numbering and returns 404s when a user switches languages. Even the standard upstream mapping files carry unvalidated rules, uneven range typos, and missing New Testament differences (see [`docs/audits/copenhagen-alliance-audit.md`](docs/audits/copenhagen-alliance-audit.md) and [`docs/audits/tvtms-cross-audit.md`](docs/audits/tvtms-cross-audit.md)).

## Lineage: building on the Copenhagen Alliance spec

Linkaverse builds directly on the [Copenhagen Alliance versification specification](https://github.com/nida-institute/versification) (`nida-institute/versification`, co-authored by UBS, Tyndale House, YouVersion, GBI, and SIL) rather than replacing it, and cross-checks it against [STEPBible TVTMS](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification). The Copenhagen Alliance repo remains the shared interchange standard for the seven textbook schemes. Linkaverse extends that foundation in five ways:

- **Audited patches to the seven base schemes.** `tools/audit_upstream.py` checks every upstream rule mechanically; 56 cited patch files under `data/patches/` repair out-of-bounds coordinates, duplicate rules, dropped Psalm headings, `FB 52696` `2ES`/`EZA` unification, and missing NT differences (with **0 round-trip failures** across 299,982 checked round trips and **60/60** disputes resolved in `docs/DISPUTES.md`).
- **Per-Bible translation profiles, not just seven textbook schemes.** `nida-institute/versification` leaves `excludedVerses` empty and stops at the seven standard files. Linkaverse profiles 1,480 YouVersion Platform Bibles (1,475 public catalog editions plus KJV 1, ESV 59, NKJV 114, NLT 116, and RVR1960 149 prepared for BYOL) plus 10 curated public-domain editions across 1,250+ languages, where 1,245 editions depart from their base scheme through printed verse bridges, critical-text omissions, or hybrid numbering (`docs/audits/yvp-profile-benchmark.md`).
- **Typed, multi-hop resolution.** Beyond flat `A -> B` pairs, Linkaverse resolves ranges, cross-chapter spans, and subverse parts (`NEH 10:2a`, `PSA 93:1b-1c`), returning explicit statuses (`exact`, `renumbered`, `split`, `merged`, `partial`, `absent_textual_variant`, `absent_canon`, `unmapped`), omission fallback anchors, and portable `linkaverse:v1` URIs.
- **Packaged zero-dependency libraries and conformance tests.** Six zero-dependency runtimes (Python, TypeScript/JavaScript, browser JS, Rust, Swift, and Kotlin) all pass the same **682/682** language-agnostic conformance vectors in CI over both full v1 bundles and ~78 KB gzipped compact v2 bundles.
- **Verification tooling, scholarly dispute registry, and interactive explorer.** Automated structure checks, a dual-model chapter verification workflow that never commits Scripture text, an append-only scholarly dispute registry (`docs/DISPUTES.md`, 60/60 closed), and the [Linkaverse Atlas](https://bdhyv.github.io/linkaverse/) web explorer.

See [`docs/prior-art.md`](docs/prior-art.md) for the full comparison across Paratext `.vrs`, `ubsicap/versification_json`, Copenhagen Alliance, TVTMS, SWORD, and existing libraries.

## What already works today

- **YouVersion Platform catalog (`data/yvp/catalog.json`) and 1,490 profiles (`registry/profiles/`):** 1,480 YouVersion Platform Bibles (1,475 public catalog editions plus KJV 1, ESV 59, NKJV 114, NLT 116, and RVR1960 149) across 1,250+ languages plus 10 curated public-domain editions, clustered by structural fingerprint (`docs/audits/yvp-fingerprint-clusters.md`), with zero Scripture text committed.
- **Upstream auditors and curated patch compiler:** `tools/audit_upstream.py` (Copenhagen Alliance), `tools/audit_tvtms.py` (STEPBible TVTMS), 56 cited patches under `data/patches/`, and `tools/compile_schemes.py` producing offline compiled schemes under `data/compiled/schemes/` with **0 round-trip failures**.
- **Zero-dependency resolvers in Python, TypeScript/JavaScript, browser JS, Rust, Swift, and Kotlin:** `packages/python/`, `packages/ts/`, `web/engine.js`, `packages/rust/`, `packages/swift/`, and `packages/kotlin/` (over full `web/bundle.json` and ~78 KB gzipped compact v2 bundles), all passing **682/682** vectors in `conformance/v1/` in CI.
- **Interactive web explorer ([Linkaverse Atlas](https://bdhyv.github.io/linkaverse/)):** Test single verses, ranges, and `linkaverse:v1` URIs across all 7 schemes and 1,490 profiles in the browser, with optional client-side YouVersion Platform API verse preview.
- **Verification and invariant pipeline (`tools/swarm/`, `tools/check_invariants.py`, `tools/validate_repo.py`):** Deterministic pre-filter, HTML bridge/omission probes, dual-worker rubric v2 chapter pilot with dispute queue, cross-runtime invariant checker, and single-command CI gatekeeper enforcing the zero-Scripture rule.

## Quick start

```bash
# 1. Validate everything and run tests + conformance suite (zero external deps)
python3 tools/validate_repo.py

# 2. Resolve references from the CLI
PYTHONPATH=packages/python python3 -m linkaverse map "PSA 22:31" --from eng --to lxx --json
PYTHONPATH=packages/python python3 -m linkaverse map "MAT 18:11" --from kjv-1769 --to niv-2011 --json

# 3. Extract a structural profile + swarm task packet for any YouVersion Platform Bible
YVP_APP_KEY=... python3 tools/yvp/extract_profile.py --bible-id 93 --probe-omissions

# 4. Fetch a transient chapter comparison pair into .cache/ for LLM alignment
YVP_APP_KEY=... python3 tools/yvp/fetch_chapter_pair.py --target-id 93 --anchor-id 3034 --book PSA --chapters 51 --out .cache/swarm/pairs/yvp-93-PSA-51.json

# 5. Recompile schemes after adding a patch under data/patches/
python3 tools/compile_schemes.py
```

## Repository layout

- `AGENTS.md`: Operating contract and onboarding guide for AI agents.
- `CONTRIBUTING.md`: Contribution workflow for humans and agents.
- `work/OPEN_TASKS.md`: Atomic, parallel-safe task menu ready to claim.
- `docs/`: Problem statement, prior art, architecture, swarm verification design, roadmap, and upstream audit reports.
- `spec/schemas/`: JSON Schema 2020-12 definitions for schemes, translation profiles, resolution results, and conformance suites.
- `data/patches/`: Surgical, cited fixes to upstream schemes.
- `data/compiled/schemes/`: Offline-ready compiled schemes generated by `tools/compile_schemes.py`.
- `registry/profiles/`: Copyright-free per-Bible structural profiles (zero Scripture text).
- `conformance/v1/`: Language-agnostic JSON test vectors.
- `packages/python/`: Zero-dependency Python reference resolver, CLI, and test suite.
- `packages/ts/`: Zero-dependency TypeScript / JavaScript resolver (`@linkaverse/core`).
- [Rust crate](packages/rust/): Zero-dependency Rust resolver supporting full v1 and compact v2 bundles.
- [Swift package](packages/swift/): Zero-dependency Swift package (Apple platforms & Linux) supporting full v1 and compact v2 bundles plus `linkaverse:v1` URI/JSON codec.
- [Kotlin package](packages/kotlin/): Zero-dependency Kotlin JVM/Android library supporting full v1 and compact v2 bundles plus `linkaverse:v1` URI/JSON codec.
- `web/`: Static Linkaverse Atlas explorer, browser engine (`engine.js`), compact bundle codec, and packed bundle (`bundle.json`).
- `tools/`: Upstream auditors, scheme compiler, repository gatekeeper, and swarm verification tools.

## License

Code and schemas in this repository are licensed under the [Apache License 2.0](LICENSE). Ingested upstream datasets retain their original open licenses (CC BY 4.0, CC BY-SA 4.0, MIT) and are attributed in source metadata.
