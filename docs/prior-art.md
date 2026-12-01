# Prior art and open gaps

Linkaverse builds on decades of open work by Bible societies, scholars, and toolmakers. This document catalogs the main open-source datasets and libraries as of late 2026 and records the specific gaps Linkaverse aims to close.

## Upstream data and standards

### Paratext `.vrs` files (UBS / SIL)
- **What it is.** Plain-text versification files shipped with Paratext and Digital Bible Library (DBL) text release bundles. Defines per-book chapter max verse counts, excluded/partial verses, and `A = B` mapping lines relative to `org.vrs`.
- **Strengths.** De facto standard across 4,000+ translation projects. Supported natively by Paratext, DBL, Scripture Burrito, and `libpalaso`.
- **Gaps.** Line-oriented custom syntax; cannot express one-to-range mappings cleanly; mapping lines were historically never mechanically validated against max verse counts.

### `ubsicap/versification_json` (MIT)
- **What it is.** Mark Howe's literal JSON conversion of Paratext `.vrs` files, adding harvested merged verses (bridges) and removing dummy `1:1` book stubs.
- **Strengths.** Clean JSON structure, MIT license, JSON Schema included.
- **Gaps.** Its own README warns that the mapping section was never validated, includes mappings from verses that do not exist in `maxVerses`, and likely contains incorrect mappings from verses that do exist.

### Copenhagen Alliance Versification Specification (`nida-institute/versification`)
- **What it is.** Joint working group output (UBS, Tyndale House, YouVersion, Global Bible Initiative, SIL). Provides the JSON Schema (`versification_schema.json`), seven standard scheme files (`org`, `eng`, `lxx`, `vul`, `rsc`, `rso`, `ethiopian_custom`), and a Python versification sniffer built on David Instone-Brewer's TVTMS rules.
- **License.** CC BY-SA 4.0 for data and docs; Apache 2.0 for code.
- **Strengths.** Closest thing to an industry standard JSON interchange format. Includes `partialVerses`, `excludedVerses`, and a sniffing rule set (`condensed_rules.json`, `merged_rules.json`).
- **Gaps.**
  - Still carries unvalidated Paratext mapping defects (see `docs/audits/`).
  - Ships as a working-group spec repo with notebooks and scripts, not as packaged multi-language libraries with a conformance suite.
  - `excludedVerses` is empty across all seven standard files; real-world translation profiles are not curated here.

### STEPBible TVTMS (`STEPBible/STEPBible-Data`, CC BY 4.0)
- **What it is.** David Instone-Brewer's Translators Versification Traditions with Methodology for Standardisation. Contains ~22,874 expanded verse-level rows across English (NRSV/KJV), Hebrew (MT), Latin (Vulgate), Greek (LXX), and ~40 named variant traditions, plus human-readable notes and chapter-level detection tests.
- **Strengths.** Deepest scholarly coverage of hybrid traditions, sub-verse splits (`!a`, `!b`), and explanatory notes ("why is this verse numbered differently?").
- **Gaps.** Distributed as a 5.8 MB custom tab-delimited text file (`$===========` delimited blocks) anchored to an English KJV/NRSV axis rather than `org`. Requires custom parsing and reconciliation with Copenhagen Alliance IDs.

### CrossWire SWORD / OSIS Av11n
- **What it is.** C++ versification tables compiled into SWORD (KJV, KJVA, NRSV, NRSVA, MT, LXX, Catholic, Catholic2, Luther, German, Synodal, SynodalProt, Vulg, etc.).
- **Strengths.** Battle-tested across decades of open-source Bible readers; broad European and Orthodox scheme coverage.
- **Gaps.** Locked into C++ header arrays and OSIS book codes; mappings between schemes are coarse and difficult to consume in modern web/mobile stacks without binding to libsword.

## Existing libraries and applications

### `sillsdev/scripture` (TypeScript) and `sillsdev/libpalaso` (C#)
- **What it is.** SIL's reference implementation of Paratext `ScrVers` versification parsing and mapping.
- **Gaps.** Mirrors Paratext `.vrs` semantics closely (including `.vrs` limitations); does not model real-world translation profiles, critical-text omission explanations, or TVTMS traditions.

### `fiapps/versiref` (Python)
- **What it is.** Clean Python Bible reference parser and manipulator with explicit awareness of versification schemes (analogous to timezone-aware `datetime`).
- **Gaps.** Uses `ubsicap/versification_json` directly and notes in its design doc that one-to-range mappings and per-Bible profiles remain open problems.

### `educational-resources-and-services/bibletags-versification` (JS)
- **What it is.** JavaScript library converting between a handful of schemes (`kjvLike`, `lxx`, `vulgate`, `synodal`) and original Hebrew/Greek locations.
- **Gaps.** Fixed set of built-in schemes; JavaScript-only; no general translation delta registry or validation pipeline.

### `genesis-ai-dev/versification-tool` (Python + Postgres + React)
- **What it is.** Full-stack translation viewer and divergence explorer built for Codex workflows. Strong formal taxonomy for divergence classification (severity 1 to 5 across `scheme`, `segment`, `text`, and `canon` layers) and multi-hop chain composition.
- **Gaps.** Heavy server application (FastAPI + Postgres + React) aimed at translation project management, not an embeddable library, open translation registry, or universal linking standard.

## What Linkaverse does differently

| Dimension | Existing tools | Linkaverse |
|---|---|---|
| Data quality | Trust upstream `.vrs` / JSON as-is | Mechanically audit every upstream source, publish defect reports, and emit a verified canonical graph |
| Granularity | 7 standard schemes | 3 layers: base schemes + tradition profiles (TVTMS) + copyright-free per-translation deltas |
| Mapping semantics | Flat 1:1 or silent drops | Lossless relation types (`exact`, `renumbered`, `split`, `merged`, `partial`, `absent_textual_variant`, `absent_canon`, `unmapped`) plus fallback anchors and notes |
| Portability | Single-language libraries or heavy servers | Spec-first JSON schemas + language-agnostic conformance suite targeting TS, Python, Rust, Swift, Kotlin |
| Discovery | Manual `.vrs` authoring | Automated structural sniffer that generates a translation profile from USFM, USX, or chapter/verse counts |
| Verification | Hand-maintained tables | Cross-check contested mappings against open word/verse alignments (Macula, BSB, Clear-Bible, eBible) |
