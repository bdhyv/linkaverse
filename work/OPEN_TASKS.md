# Open tasks for humans and agents

Pick one atomic task below. Each task touches isolated files so multiple contributors and agents can work in parallel without merge conflicts.

Run `python3 tools/validate_repo.py` before opening a pull request or pushing.

## Track Y (Priority): YouVersion Platform catalog swarm (1,479 Bibles)

The full public catalog of **1,479 YouVersion Platform Bibles across 1,259 languages** is checked into `data/yvp/catalog.json`. Every Bible can be profiled into `registry/profiles/yvp-<id>-<abbr>.json` (structural metadata only, zero Scripture text) using `tools/yvp/extract_profile.py`, and its flagged divergent chapters verified via dual-agent verse-block comparison (`tools/yvp/fetch_chapter_pair.py` + `tools/swarm/adjudicate.py`).

Set `YVP_APP_KEY` in your environment (free at https://platform.youversion.com) and claim one sharded batch below:

- [ ] **Y1 (English & major European Biblica/PD editions):** Verify `maxVerseOverrides` and flagged divergent chapters for `en` (20 Bibles), `es` (8), `de` (7), `fr` (6), `ru` (5), `pl` (5), `pt` (4), `sv` (4).
- [ ] **Y2 (Biblica 68-Bible catalog):** Extract structural profiles for all 68 Biblica Bibles in `data/yvp/catalog.json`, cluster identical fingerprints, and run dual-agent verification on every unique non-`eng` divergence pattern.
- [ ] **Y3 (Major Asian & Middle Eastern languages):** Extract and verify `ar`, `zh`, `ko`, `ja`, `hi`, `sa` editions in `data/yvp/catalog.json`.
- [ ] **Y4 (Deuterocanon & Orthodox/Vulgate editions):** Filter `data/yvp/catalog.json` for Bibles with `bookCount > 66` (e.g., `42:CPDV`, `206:WEBUS`, `45:CSLAV`), extract profiles, and verify deuterocanon chapter/verse shifts (`DAG`, `ESG`, `BAR`, `TOB`, `SIR`, `PSA`).
- [ ] **Y5 (Long-tail Wycliffe / TWFTW / Seed Company / Pioneer fingerprint sweep):** Run `tools/yvp/extract_profile.py` (1 `/index` call per Bible, respecting rate limits) across ID shards (`1-1000`, `1001-2000`, `2001-3000`, `3001-5000`), group Bibles by identical SHA-256 structural fingerprint, and run LLM chapter-block verification once per distinct fingerprint cluster!
- [ ] **Y6 (Batch runner & fingerprint clusterer `tools/yvp/cluster_fingerprints.py`):** Build a script that groups all extracted `registry/profiles/yvp-*.json` by `fingerprint` so swarm workers verify each unique structural pattern once instead of repeating identical work across hundreds of Bibles.

## Track A: Curated upstream patches (`data/patches/`)

Use `docs/audits/copenhagen-alliance-audit.md` and `docs/audits/tvtms-cross-audit.md` as your source of truth. One topic per patch file, with citations and provenance tier. After adding a patch, run `python3 tools/compile_schemes.py` and add matching test vectors to `conformance/v1/`.

- [ ] **A1 (`lxx` duplicate Daniel rules):** Reconcile the 62 duplicate source mappings in `lxx` (`DAG 4:1-3` vs `DAG 4:1-2` and `DAG 5:1-30` vs `DAG 5:1-31`) in `data/patches/lxx/daniel-dedup.json`.
- [ ] **A2 (`eng` OT sub-verse splits):** Add cited patches in `data/patches/eng/ot-subverse-splits.json` for `1CH 12:4a/b`, `1KI 22:43a/b`, `1SA 20:42a/b`, `ISA 63:19/64:1`, and `PSA 13:5-6` documented in `docs/audits/tvtms-cross-audit.md`.
- [ ] **A3 (`rso` out-of-bounds audit):** Audit the 73 source-out-of-bounds rules in `rso` (`docs/audits/copenhagen-alliance-audit.md`) against Russian Synodal 1876 (public domain) and author `data/patches/rso/`.
- [ ] **A4 (`rsc` uneven ranges & duplicates):** Fix the 2 uneven ranges and 4 duplicate sources in `rsc` (`data/patches/rsc/`).
- [ ] **A5 (`org` `S3Y -> DAG` self-reference):** Decide and document how `org.json` should represent `S3Y` vs `DAG` (since `DAG` is absent from `org.maxVerses`) and clean up the 8 target-out-of-bounds entries.
- [ ] **A6 (`ethiopian_custom` cleanup):** Audit the 119 source-out-of-bounds rules and 4 uneven ranges in `ethiopian_custom`.

## Track B: Copyright-free translation profiles (`registry/profiles/`)

Remember: **zero copyrighted Scripture text.** Commit structural metadata only (baseScheme, canon, maxVerseOverrides, omissions, bridges, mappingOverrides). One file per profile (`registry/profiles/<id>.json`).

- [ ] **B1 (`esv-2016`):** English Standard Version structural profile (critical-text omissions + `REV 12:17` boundary quirk documented in TVTMS).
- [ ] **B2 (`nrsv-1989`):** NRSV structural profile (matches TVTMS English standard: `2CO 13:13`, `3JN 1:15`, `REV 12:18`, 66-book or deuterocanon variant).
- [ ] **B3 (`bsb`):** Berean Standard Bible (public domain / CC0) structural profile + verification against BSB open tables.
- [ ] **B4 (`web`):** World English Bible (public domain) structural profile.
- [ ] **B5 (`syno-1876`):** Russian Synodal 1876 (public domain) structural profile (inherits `rso`/`rsc`, `ROM 14:24-26`, Psalm numbering).
- [ ] **B6 (`lut-1912`):** German Luther 1912 (public domain) hybrid structural profile (verify against TVTMS German/Luther notes).
- [ ] **B7 (`rvr-1909`):** Spanish Reina-Valera 1909 (public domain) structural profile.
- [ ] **B8 (`lsg-1910`):** French Louis Segond 1910 (public domain) structural profile.

## Track C: Conformance suite expansion (`conformance/v1/`)

Add sharded suite files (`conformance/v1/<topic>.json`) following `spec/schemas/conformance-suite.schema.json`. Every vector must be verified against compiled schemes or TVTMS.

- [ ] **C1 (`psalms.json`):** 40+ vectors covering Psalms 9-10 merge, 114-115 merge, 116 split, 147 split, 151 (`PS2`), and two-verse superscriptions (`PSA 51, 52, 54, 60`) across `org`, `eng`, `lxx`, `vul`, `rso`, `rsc`.
- [ ] **C2 (`chapter-boundaries.json`):** 30+ vectors covering `GEN 31-32`, `EXO 8`, `LEV 5-6`, `NUM 16-17/25-26/29-30`, `1SA 20-21`, `1KI 4-5`, `NEH 3-4`, `ISA 8-9/63-64`, `DAN 3-4`, `HOS 1-2/11-14`, `JOL 2-4`, `JON 1-2`, `MAL 3-4`.
- [ ] **C3 (`nt-variants.json`):** Vectors for all 16 critical-text omissions (`MAT 17:21` through `ROM 16:24`) between `kjv-1769` and `niv-2011`, plus `ACT 19:40-41`, `2CO 13:12-14`, `3JN 1:14-15`, `REV 12:18/13:1`.
- [ ] **C4 (`ranges-and-bridges.json`):** Cross-chapter ranges, verse bridges (`GEN 1:1-2`), and round-trip invariants.

## Track D: Multi-language resolvers & tooling

- [ ] **D1 (TypeScript package `packages/ts/`):** Zero-dependency TypeScript implementation of `LinkaverseEngine` reading `data/compiled/schemes/` and `registry/profiles/`, passing 100% of `conformance/v1/*.json`.
- [ ] **D2 (Rust crate `packages/rust/`):** Zero-dependency Rust crate passing 100% of `conformance/v1/*.json`.
- [ ] **D3 (USFM/USX structural extractor `tools/extract_structure.py`):** Parse a local USFM or USX directory into the structural JSON format consumed by `tools/swarm/prefilter.py` (maxVerses, skippedVerses, bridges, zero text persisted).
- [ ] **D4 (Structural sniffer `tools/sniff.py`):** Score an input structure JSON against all compiled schemes and TVTMS chapter rules to output a draft `TranslationProfile` with confidence score.
- [ ] **D5 (Swarm pilot runner `tools/swarm/run_pilot.py`):** Connect `prefilter.py` and `adjudicate.py` to an open-licensed corpus (for example, Russian Synodal 1876 or Clementine Vulgate vs OSHB/SBLGNT) to test end-to-end dual-model chapter verification.
- [ ] **D6 (Linkaverse URI spec `spec/link-format.md`):** Formalize a portable URI and JSON envelope for deep-linking Bible passages across translations with graceful fallback semantics.
