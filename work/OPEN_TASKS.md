# Open tasks for humans and agents

Pick one atomic task below. Each task touches isolated files so multiple contributors and agents can work in parallel without merge conflicts.

Run `python3 tools/validate_repo.py` before opening a pull request or pushing.

## Track Y (Priority): YouVersion Platform catalog swarm (1,479 Bibles)

The full public catalog of **1,479 YouVersion Platform Bibles across 1,259 languages** is checked into `data/yvp/catalog.json`. Every Bible can be profiled into `registry/profiles/yvp-<id>-<abbr>.json` (structural metadata only, zero Scripture text) using `tools/yvp/extract_profile.py`, and its flagged divergent chapters verified via dual-agent verse-block comparison (`tools/yvp/fetch_chapter_pair.py` + `tools/swarm/adjudicate.py`).

Set `YVP_APP_KEY` in your environment (free at https://platform.youversion.com) and claim one sharded batch below:

- [ ] **Y1 (English & major European Biblica/PD editions):** Structural profiles extracted for all `en`, `es`, `de`, `fr`, `ru`, `pl`, `pt`, `sv` editions in `registry/profiles/yvp-*.json`. Completed live HTML-marker verification of [NT boundaries](../docs/audits/yvp-nt-boundary-verification.md) (830 profiles), [full-Bible critical-text omissions](../docs/audits/yvp-full-bible-omissions.md) (205 full Bibles, 187 omissions + 495 bridges), and [multi-chapter OT hybrid boundaries](../docs/audits/yvp-ot-hybrid-verification.md) (520 verified rules across 33 profiles including `CES1613`, `SKB`, `NUB`, `OST`, `BBB`, `DA1871`, `LSG`, `SNPD4`, `SNP`, `HTB`, `UKRK`, `DB1885`, `ENGGNV`). [French OT renumbering](../docs/audits/yvp-french-ot-renumbering.md): `LSG` and `OST` 2 Samuel 19 and Daniel 4 plus `OST` Nehemiah 10 passed dual-agent verification against a Hebrew-numbered anchor; `LSG` Nehemiah 10 divides Original 10:2 across its first two verses, now mapped with subverse rules. A [second batch](../docs/audits/yvp-french-ot-renumbering-2.md) verified 13 more `LSG`/`OST` chapter shifts against Hebrew numbering, corrected `LSG` Numbers 17, and queued four clause-level disputes. Those were [ruled on 2026-12-02](../docs/audits/yvp-french-ot-dispute-rulings.md): `OST` Genesis 32, Deuteronomy 23 and Leviticus 6 and `LSG` Deuteronomy 29 now carry subverse rules. The curated `lsg-1910` profile now carries every `yvp-93-lsg` Old Testament chapter shift. Remaining: dual-agent chapter verification for single-chapter divergences and bridged paraphrase chapters (e.g. 17 bridged chapters in `HTB`).
- [ ] **Y2 (Biblica 68-Bible catalog):** All 67 indexable Biblica structural profiles extracted and clustered in `docs/audits/yvp-fingerprint-clusters.md` (`yvp-24-hd` returns an empty `/index`), with NT boundaries, critical-text omissions, and multi-chapter OT hybrid boundaries (`NUB`, `HTB`, `SNPD4`, `SNP`, `ALBB`) verified live. [Ruth 4 in HTB and JCB](../docs/audits/yvp-ruth-4-bridges.md) passed full-chapter dual-agent verification, as did [Ezekiel 2 (HTB and JCB) and Isaiah 20 (JCB)](../docs/audits/yvp-ezekiel-isaiah-psalm125.md). Remaining: dual-agent verification on other bridged paraphrase chapters (`HTB`, `JCB`) and single-chapter divergences.
- [ ] **Y3 (Major Asian & Middle Eastern languages):** Structural profiles extracted for `ar`, `zh`, `ko`, `ja`, `id`, `vi`, `th` editions (including `JCB` 100 overrides, `KLB` 26 overrides, `PCB` 40 overrides). The 2026-12-01 Platform index sweep covers all 6 Hindi and 22 Sanskrit catalog entries (27 new profiles, 1 existing, 7 distinct chapter-count fingerprints across the 28). Next: dual-agent chapter verification.
- [ ] **Y4 (Deuterocanon & Orthodox/Vulgate editions):** Extracted `42:CPDV`, `206:engWEBUS`, `823:VULG`, `2307:nld1939`, `3953:MKongoBu`, `45:CSLAV` (`15:Bible21` returned HTTP 403 on public test key). [CPDV Psalm 125](../docs/audits/yvp-ezekiel-isaiah-psalm125.md) was verified against Vulgata latina. Next: verify deuterocanon chapter/verse shifts (`DAG`, `ESG`, `BAR`, `TOB`, `SIR`, `PSA`) via dual-agent chapter comparison.
- [x] **Y5 (Long-tail Wycliffe / TWFTW / Seed Company / Pioneer fingerprint sweep):** Extracted all **1,475 / 1,479** accessible indexed YouVersion Platform Bibles across the entire catalog (4 unextractable: `15:Bible21` and `76:HPB` return HTTP 403; `24:HD` and `3621:bho` return 0 indexed books), clustered into 908 distinct SHA-256 fingerprints (`docs/audits/yvp-fingerprint-clusters.md`), and live-probed critical-text NT omissions and in-chapter NT verse bridges across **100% of all 1,438 NT-bearing profiles** ([full-Bible audit](../docs/audits/yvp-full-bible-omissions.md) + [NT-only/partial-NT audit](../docs/audits/yvp-nt-catalog-omissions.md): 752 newly verified omissions + 8,119 newly verified NT verse bridges).
- [x] **Y6 (Batch runner & fingerprint clusterer):** Built `tools/yvp/batch_extract.py` and `tools/yvp/cluster_fingerprints.py` (strictly validated deterministic JSON worklist by default, plus `--markdown-out` / `--json-out` audit reports), extracted 123 YVP profiles into 71 distinct SHA-256 structural clusters (`docs/audits/yvp-fingerprint-clusters.md`).

[Five additional Y1–Y4 chapter checks](../docs/audits/yvp-deuteronomy-ecclesiastes-psalms.md) cover Dutch and Japanese Deuteronomy 34, Japanese Ecclesiastes 1, and CPDV Psalms 15 and 92.

## Track A: Curated upstream patches (`data/patches/`)

Use `docs/audits/copenhagen-alliance-audit.md` and `docs/audits/tvtms-cross-audit.md` as your source of truth. One topic per patch file, with citations and provenance tier. After adding a patch, run `python3 tools/compile_schemes.py` and add matching test vectors to `conformance/v1/`.

- [x] **A1 (`lxx` duplicate Daniel rules):** Reconciled the 62 duplicate source mappings in `lxx` in `data/patches/lxx/daniel-dedup.json`.
- [x] **A2 (`eng` OT sub-verse splits):** Added TVTMS-cited patches in `data/patches/eng/ot-subverse-splits.json` for `1CH 12:4a/b`, `1KI 22:43a/b`, `1SA 20:42a/b`, `ISA 63:19/64:1`, and `PSA 13:5-6`.
- [x] **A3 (`rso` out-of-bounds audit):** [Audited all 73 rules](../docs/audits/rso-source-bounds.md) against the Orthodox Synodal edition and Paratext. Removed one invalid Esdras alias. The 72 generated Esther rules still need edition-specific alignment.
- [x] **A4 (`rsc` uneven ranges & duplicates):** Fixed duplicate source mappings and typed Psalm splits in `data/patches/rsc/psalm-dedup-and-splits.json`.
- [x] **A5 (`org` `S3Y -> DAG` self-reference):** Decide and document how `org.json` should represent `S3Y` vs `DAG` (since `DAG` is absent from `org.maxVerses`) and clean up the 8 target-out-of-bounds entries.
- [x] **A6 (`ethiopian_custom` audit):** [Reviewed all 119 source-bound findings and four unequal ranges](../docs/audits/ethiopian-custom-source-bounds.md). Restored five source chapter tables. Further alignment work remains for the documented conflicts.

## Track B: Copyright-free translation profiles (`registry/profiles/`)

Remember: **zero copyrighted Scripture text.** Commit structural metadata only (baseScheme, canon, maxVerseOverrides, omissions, bridges, mappingOverrides). One file per profile (`registry/profiles/<id>.json`).

- [x] **B1 (`esv-2016`):** [English Standard Version 2016](../docs/audits/esv-2016-profile.md) structural profile (16 critical-text omissions + TVTMS-verified `REV 12:17 -> REV 12:17-18` boundary).
- [x] **B2 (`nrsv-1989`):** [New Revised Standard Version 1989](../docs/audits/nrsv-1989-profile.md) 66-book structural profile (TVTMS English/Greek standard: `2CO 13:13`, `3JN 1:15`, `REV 12:18` + 16 critical-text omissions).
- [x] **B3 (`bsb`):** Berean Standard Bible structural profile verified against the [publisher translation table](../docs/audits/bsb-profile.md).
- [x] **B4 (`web`):** [World English Bible Classic](../docs/audits/web-profile.md), American English with the Apocrypha.
- [x] **B5 (`syno-1876`):** [Russian Synodal 1876, 66-book edition](../docs/audits/syno-1876-profile.md), with checks for Romans and Psalm numbering.
- [x] **B6 (`lut-1912`):** [Luther 1912, German-numbered edition](../docs/audits/lut-1912-profile.md), verified against the Toledot XML and the STEPBible diagnostics.
- [x] **B7 (`rvr-1909`):** Spanish Reina-Valera 1909 structural profile from the [versioned USX release](../docs/audits/rvr-1909-profile.md).
- [x] **B8 (`lsg-1910`):** [Louis Segond 1910](../docs/audits/lsg-1910-profile.md), verified against Platform 93 and the eBible USFM.

## Track C: Conformance suite expansion (`conformance/v1/`)

Add sharded suite files (`conformance/v1/<topic>.json`) following `spec/schemas/conformance-suite.schema.json`. Every vector must be verified against compiled schemes or TVTMS.

- [x] **C1 (`psalms.json`):** 20 vectors covering Psalms 9-10 merge, 114-115 merge, 116 split, 147 split, and two-verse superscriptions (`PSA 51, 52, 54, 60`) across `org`, `eng`, `lxx`, `vul`, `rso`, `rsc`.
- [x] **C2 (`chapter-boundaries.json`):** 26 vectors covering `GEN 31-32`, `EXO 8`, `LEV 5-6`, `NUM 16-17/25-26/29-30`, `1SA 20-21`, `1KI 4-5`, `NEH 3-4`, `ISA 8-9/63-64`, `DAN 3-4`, `HOS 1-2/11-14`, `JOL 2-4`, `JON 1-2`, `MAL 3-4`, and OT sub-verse splits.
- [x] **C3 (`nt-variants.json`):** 18 vectors covering critical-text omissions (`MAT 17:21` through `ROM 16:24`) between `kjv-1769` and `niv-2011`, plus `ACT 19:40-41`, `2CO 13:12-14`, `3JN 1:14-15`, `REV 12:18/13:1`.
- [x] **C4 (`ranges-and-bridges.json`):** Cross-chapter ranges, Psalm range merges/splits, partial-omission ranges, multi-hop chains, and live-verified hybrid YVP overrides (`yvp-93-lsg`, `yvp-111-niv11`).

## Track D: Multi-language resolvers & tooling

- [x] **D1 (TypeScript package `packages/ts/`):** Zero-dependency TypeScript implementation (`@linkaverse/core`) of `LinkaverseEngine` reading `data/compiled/schemes/` and `registry/profiles/`, passing 100% of all 82 `conformance/v1/*.json` vectors under Node 22 native test runner and GitHub Actions CI.
- [x] **D2 (Rust crate `packages/rust/`):** [Zero-dependency Rust resolver](../packages/rust/) passing the full `conformance/v1/*.json` suite in CI.
- [x] **D3 (USFM/USX structural extractor `tools/extract_structure.py`):** Parse a local USFM or USX directory into the structural JSON format consumed by `tools/swarm/prefilter.py` (maxVerses, skippedVerses, bridges, zero text persisted).
- [x] **D4 (Structural sniffer `tools/sniff.py`):** Scores an input structure JSON (stdin or `--structure`) against all compiled schemes, detects hybrid patterns and existing fingerprint cluster matches, and emits either a diagnostic report or a draft `TranslationProfile`.
- [x] **D5 (Swarm pilot runner `tools/swarm/run_pilot.py`):** End-to-end deterministic runner connecting `extract_structure.py` -> `sniff.py` -> `prefilter.py` -> `adjudicate.py` -> `apply_consensus.py` with dispute packet emission, strict zero-text enforcement, and unit tests (`packages/python/tests/test_run_pilot.py`). [Two-model Latin Psalm 147 pilot](../docs/swarm-verification.md#running-a-chapter-pilot).
- [x] **D6 (Linkaverse URI spec `spec/link-format.md`):** Formalize a portable URI and JSON envelope for deep-linking Bible passages across translations with graceful fallback semantics.

## Track E (Priority): YVP verse-range translation accuracy, triage & compact runtime

Near-term focus: reliable verse-range-to-verse-range resolution across YouVersion Platform Bibles, with measurable accuracy gains over base-scheme mapping and minimal client payload size.

- [x] **E1 (Exhaustive divergent-coordinate & range invariant checker `tools/check_invariants.py`):** Derive the complete set of coordinates that diverge across the 7 compiled schemes and 1,485 translation profiles, plus multi-verse ranges straddling those boundaries (omissions, bridges, hybrid OT/NT chapter breaks, and Psalm merges/splits). Verify monotonic range ordering, round-trip consistency, zero crashes, and Python/TypeScript/browser parity on every divergent coordinate and high-traffic passage. [Coverage, reproduction and outstanding findings](../docs/audits/resolver-invariants.md).
- [x] **E2 (Base-scheme vs per-profile A/B accuracy benchmark `tools/yvp/benchmark_profiles.py`):** Quantitatively compare naive base-scheme resolution against full `TranslationProfile` resolution across all 1,475 YVP Bibles on divergent single verses and multi-verse ranges. Output a reproducible Markdown/JSON report quantifying how many coordinates change (omissions caught, bridges respected, hybrid OT/NT boundaries corrected) and ranking the highest-impact remaining unmapped divergences. [Benchmark results](../docs/audits/yvp-profile-benchmark.md).
- [x] **E3 (Cluster-weighted swarm triage queue `tools/swarm/triage.py`):** [Rank chapter checks and reviewer disputes](../docs/swarm-verification.md#choosing-the-next-yvp-chapter) using current YVP profiles and edition-specific review evidence.
- [x] **E4 (Cross-lingual verification rubric for dual-agent adapters `docs/swarm-verification.md` + `tools/swarm/chapter_pilot.py`):** Strengthen the dual-worker alignment prompt and adjudication metadata with explicit translate-to-English-before-comparing guidance for non-English YVP Bibles, adjacent-verse trap checks (same chapter, off-by-one verse), per-verse confidence scores (0-100), and range-boundary verification while preserving strict zero-text persistence.
- [x] **E5 (Compact delta-encoded wire format for client SDKs `tools/build_bundle.py` + `web/engine.js` + `packages/ts/`):** Add a `--compact` runtime bundle format that omits verbose per-rule prose notes and encodes parallel ranges with compact numeric offsets (`vs`, `ve`, `co`, `vo`, optional target book), keeping the full 1,485-profile YVP resolver under ~80 KB gzipped for mobile and edge runtimes while keeping human-readable JSON in `registry/`. [Compact bundle usage and wire format](../docs/compact-bundle.md).
- [x] **E6 (Range edge cases: bridges, omissions, and sectioned deuterocanon chapters):** Audit and extend `packages/python/`, `packages/ts/`, and `web/engine.js` (plus `conformance/v1/`) for verse ranges that start or end inside a YVP verse bridge (`ev` span), straddle a critical-text omission (for example `MAT 17:20-22` into an omitting Bible), cross hybrid OT/NT chapter breaks (`GEN 31:54-32:2`, `REV 12:17-13:2`, `MAL 3:18-4:6`), or reference sectioned deuterocanon chapters such as Greek Esther additions (`ESG`).
