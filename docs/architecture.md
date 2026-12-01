# Architecture

Linkaverse separates versification into three independent layers, backs them with an automated validation pipeline, and enforces identical behavior across languages through a shared conformance suite.

## 1. Three-layer data model

```
Layer 3: Resolution Graph & API
         map(ref, from=profileA, to=profileB) -> ResolutionResult
                ^
                | composes through canonical hub (org) or shared ancestor
                |
Layer 2: Translation Profiles (copyright-free per-Bible structural deltas)
         baseScheme + maxVerseOverrides + omissions + bridges + customMappings
                ^
                | inherits from
                |
Layer 1: Validated Canonical Schemes & Traditions
         org (hub), eng, lxx, vul, rso, rsc, ethiopian_custom + TVTMS traditions
```

### Layer 1: Canonical schemes (`spec/schemas/versification-scheme.schema.json`)

Every scheme defines:
- `id`: Short canonical identifier (`org`, `eng`, `lxx`, `vul`, `rso`, `rsc`, `ethiopian_custom`, or tradition IDs such as `luther`, `nrsv`, `kjv`).
- `basedOn`: Parent numbering space (`null` only for the root hub `org`).
- `maxVerses`: Map of USFM 3-letter book code to array of last verse numbers per chapter.
- `mappings`: Structured mapping rules supporting `1:1`, `1:N` (split), `N:1` (merge), `N:M` (aligned range), and sub-verse parts (`a`, `b`, etc.), plus verse `0` for Psalm superscriptions. Unlike Paratext `.vrs`, every mapping rule carries an explicit relation kind and optional provenance/note.
- `partialVerses`: Verses divided into sub-verse parts.
- `excludedVerses`: Verses absent from the scheme itself.

The root uses standalone `S3Y 1:1-67` for the Song of the Three. Its book table has no `DAG` entry. Editions with the addition inside Daniel map into the root through their own scheme. Compilation requires an explicit disposition for upstream root rows that imply an outgoing edge. The raw audit retains all eight rows for comparison. [Root patch](../data/patches/org/s3y-root.json)

### Layer 2: Translation profiles (`spec/schemas/translation-profile.schema.json`)

Real Bibles diverge from the seven schemes. A translation profile describes one specific edition (for example, `niv-2011`, `esv-2016`, `kjv-1769`, `syno-1876`, `rvr60`, `lut-2017`) using **only structural metadata** and **zero copyrighted text**:
- `baseScheme`: The scheme it inherits from (for example, `eng`).
- `canon`: Books present in this edition (for example, 66-book Protestant, 73-book Catholic, Orthodox, NT-only).
- `omissions`: Verses skipped in numbering, tagged with a reason (`textual_variant`, `editorial`, `untranslated`) and a nearest-neighbor anchor (for example, `MAT 18:11` -> reason `textual_variant`, neighbors `["MAT 18:10", "MAT 18:12"]`).
- `bridges`: Merged verse ranges rendered as one unit (for example, `GEN 1:1-2`).
- `overrides`: Chapter-level or verse-level mapping overrides where a hybrid Bible departs from its base scheme (for example, a Bible that is `eng` except `MAL 3:19-24` follows `org`).
- `fingerprint`: Deterministic hash of the edition's chapter/verse counts so clients can match an unknown Bible structure against known profiles.

### Layer 3: Lossless resolution results (`spec/schemas/resolution-result.schema.json`)

Resolving `sourceRef` from `source` to `target` never returns a bare string. It returns a typed `ResolutionResult`:

- `status`:
  - `exact`: Same book, chapter, and verse scope.
  - `renumbered`: 1:1 equivalent text at a different verse, chapter, or book coordinate.
  - `split`: One source verse maps to multiple target verses or a target range (`PSA 51:0` eng -> `PSA 51:1-2` org).
  - `merged`: Multiple source verses map into one target verse or a target bridge (`GEN 1:2` -> `GEN 1:1-2`).
  - `partial`: Maps to or from a sub-verse portion (`REV 12:18` org -> `REV 13:1a` kjv).
  - `absent_textual_variant`: Target edition omits this verse due to manuscript tradition (`MAT 18:11` kjv -> niv).
  - `absent_canon`: Target edition does not include this book or deuterocanonical addition (`TOB 1:1` vul -> niv).
  - `unmapped`: No validated path exists between source and target.
- `targets`: Ordered list of resolved `VerseRange` objects (empty only for `absent_*` and `unmapped`).
- `fallback`: Suggested safe reading anchor when `targets` is empty (for example, `MAT 18:10-12` for an omitted verse), so apps can avoid hard 404s.
- `hops`: Optional trace showing how the resolver composed `source -> sharedAncestor -> target`.
- `note`: Optional human-readable explanation (drawn from TVTMS or curated scholarly notes).

## 2. Composition and range semantics

### Multi-hop composition
Every scheme forms a tree rooted at `org`. To map from `A` to `B`:
1. Find the nearest common ancestor `H` of `A` and `B` (avoiding unnecessary hops through `org` when two translations share a closer parent like `eng`).
2. Lift `ref` from `A` to `H`, applying translation deltas first and scheme mappings second.
3. Project from `H` to `B`, applying inverse scheme mappings first and target translation deltas (bridges, omissions) second.
4. Compute the composed relation type cleanly (for example, `renumbered` + `merged` -> `merged`, `exact` + `absent_textual_variant` -> `absent_textual_variant`).

### Range-hull resolution
When mapping a multi-verse or cross-chapter range `[start, end]`:
- Do not map only the two endpoints blindly; verses inside a range can invert order (LXX Jeremiah), split across chapters (Joel 2-3), or contain omitted verses.
- Expand or segment the range along mapping boundaries, resolve each segment, preserve document order in the target scheme, and coalesce contiguous target segments into minimal ranges.
- When a single boundary endpoint maps to a range (for example, start maps to `18:33-34`), take the start of the mapped range for the lower bound and the end for the upper bound.

## 3. Upstream ingestion and mathematical auditing

Before any upstream dataset enters Linkaverse's canonical build, the audit pipeline checks six invariants:
1. **Valid coordinates.** Every mapped source ref exists within `source.maxVerses`, and every mapped target ref exists within `base.maxVerses` (accounting for verse `0` superscriptions).
2. **Cardinality balance.** Range-to-range mappings (`A:1-N -> B:1-M`) have equal length (`N == M`) unless explicitly marked as a `split` or `merge`.
3. **No duplicate/conflicting sources.** A single source coordinate does not map to two incompatible targets.
4. **Verse-count accountability.** Whenever `scheme.maxVerses[book][ch]` differs from `base.maxVerses[book][ch]`, there is either an explicit mapping rule, an explicit exclusion, or an explicit documented gap.
5. **Round-trip consistency.** Mapping `A -> org -> A` returns the original scope (or flags an intentional non-bijective merge/split).
6. **Cross-source triangulation.** Compare Copenhagen Alliance mappings against STEPBible TVTMS and flag disagreements for scholarly review or alignment-backed verification.

## 4. Versification sniffer

Given any Bible's chapter/verse counts (from USFM, USX, JSON metadata, or an API structure response):
1. Compute a structural vector across known diagnostic chapters (Psalms 3, 9-10, 22-23, 51, 114-116, 147; Malachi 3-4; Joel 2-4; Exodus 8, 20; 2 Corinthians 13; 3 John 1; Revelation 12-13; plus the 16 critical-text NT verses).
2. Score candidate base schemes and TVTMS chapter-level rules.
3. Emit a ready-to-use `TranslationProfile` JSON containing the best `baseScheme`, detected `omissions`, detected `bridges`, and any per-chapter deviations, along with a confidence score and ambiguous-chapter report.

## 5. Multi-language portability

Bible software runs everywhere: web (TypeScript), servers and data pipelines (Python, Go, Rust), iOS (Swift), and Android (Kotlin). Rather than porting logic ad hoc:
- Keep canonical data compiled into compact, deterministic JSON (and optional binary/packed form for mobile bundles under ~50 KB gzipped).
- Maintain a single language-agnostic conformance suite under `conformance/v1/`.
- Every language implementation runs the exact same conformance suite in CI.
