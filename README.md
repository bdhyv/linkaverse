# Linkaverse

An open-source data model, validation toolchain, translation profile registry, and multi-language SDK suite for Bible versification.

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

## SDKs

Linkaverse ships **six zero-dependency runtime SDKs**, tested against the same [language-agnostic conformance vectors](conformance/v1/) in CI. Every runtime executes **100% offline** with zero network calls and zero embedded Scripture text, supports both string profile IDs (`"yvp-59-esv"`) and numeric YouVersion Bible IDs (`59` for ESV, `116` for NLT), and implements the portable `linkaverse:v1` URI/JSON codec (`spec/link-format.md`).

| Runtime | Location | Data input | Numeric YouVersion ID API | Test command |
|---|---|---|---|---|
| **TypeScript / Node** | [`packages/ts/`](packages/ts/) (`@linkaverse/core`) | Directories, v1 JSON, compact v2 JSON | `profileIdForYouVersion(id)` / `resolveYouVersion(ref, src, dst)` | `node --test packages/ts/tests/conformance.test.ts` |
| **Browser / Edge JS** | [`web/engine.js`](web/engine.js) | v1 JSON, compact v2 JSON | `profileIdForYouVersion(id)` / `resolveYouVersion(ref, src, dst)` | `node --test packages/ts/tests/conformance.test.ts` |
| **Rust** | [`packages/rust/`](packages/rust/README.md) | v1 JSON, compact v2 JSON | `profile_id_for_youversion(id)` / `resolve_youversion(ref, src, dst)` | `cargo test --locked --offline --manifest-path packages/rust/Cargo.toml` |
| **Swift** | [`packages/swift/`](packages/swift/README.md) | v1 JSON, compact v2 JSON | `profileId(forYouVersionId:)` / `resolve(_:fromYouVersion:toYouVersion:)` | `swift test --package-path packages/swift` |
| **Kotlin (JVM / Android)** | [`packages/kotlin/`](packages/kotlin/README.md) | v1 JSON, compact v2 JSON | `profileIdForYouVersion(id)` / `resolveYouVersion(ref, src, dst)` | `gradle -p packages/kotlin test --no-daemon` |
| **Python** | [`packages/python/`](packages/python/) | Directories (`data/compiled/`, `registry/profiles/`) | `profile_id_for_youversion(id)` / `resolve_youversion(ref, src, dst)` | `python3 tools/validate_repo.py` |

### How data bundles & offline usage work

**SDK packages contain only resolver code—no data bundle is embedded inside them.** You supply the versification data at initialization, which decouples mapping updates from SDK releases:

1. **Get a data bundle** (all 7 schemes + 1,490 profiles):
   - **Compact v2 (~79 KiB gzipped, recommended for mobile, web, and edge):** download from [`https://bdhyv.github.io/linkaverse/bundle.compact.json`](https://bdhyv.github.io/linkaverse/bundle.compact.json) or build locally with `python3 tools/build_bundle.py --compact --out bundle.compact.json` (see [`docs/compact-bundle.md`](docs/compact-bundle.md)).
   - **Full v1 (~223 KiB gzipped, includes catalog display names, fingerprints, and prose notes):** download from [`https://bdhyv.github.io/linkaverse/bundle.json`](https://bdhyv.github.io/linkaverse/bundle.json) or use the committed `web/bundle.json`.
   - **Directory mode (Python & Node):** load directly from a checkout of `data/compiled/schemes/` and `registry/profiles/` without packing a bundle.
2. **Choose your delivery model:**
   - **100% offline (zero network ever):** ship `bundle.compact.json` as a local asset inside your app (iOS app bundle, Android `assets/`, Rust `include_str!`, etc.) and swap in a newer JSON file whenever you cut an app build.
   - **Offline-first with over-the-air data updates:** ship a local copy as your default fallback, and optionally fetch a fresher `bundle.compact.json` in the background when online. New translation profiles and verified chapter mappings then roll out without an SDK upgrade or an app-store release.

### Quick SDK examples

```ts
// TypeScript / Node (packages/ts)
import fs from "node:fs";
import { LinkaverseEngine } from "./packages/ts/src/index.ts";

const bundle = JSON.parse(fs.readFileSync("bundle.compact.json", "utf8"));
const engine = LinkaverseEngine.fromBundle(bundle);

engine.resolve("PSA 22:31", "eng", "lxx");        // { status: "renumbered", targets: ["PSA 21:32"], ... }
engine.resolveYouVersion("REV 12:17", 59, 116);   // ESV (59) -> NLT (116): { status: "split", targets: ["REV 12:17-18"], ... }
engine.resolveYouVersion("MAT 12:47", 116, 59);   // NLT (116) -> ESV (59): { status: "absent_textual_variant", fallback: { ref: "MAT 12:46-48", inFootnote: true } }
```

```python
# Python (packages/python) — loads data/compiled/schemes/ and registry/profiles/
from linkaverse import LinkaverseEngine
engine = LinkaverseEngine.from_directories()

engine.resolve("MAT 18:11", "kjv-1769", "niv-2011")
engine.resolve_youversion("NUM 1:20", 59, 116)    # ESV (59) -> NLT (116): merged ["NUM 1:20-21"]
```

```swift
// Swift (packages/swift)
let bundleData = try Data(contentsOf: bundleURL) // local app asset or cached bundle.compact.json
let engine = try LinkaverseEngine(bundleData: bundleData)
let res = try engine.resolve("REV 12:17", fromYouVersion: 59, toYouVersion: 116)
```

```kotlin
// Kotlin (packages/kotlin)
val bundleJson = bundleFile.readText() // local app asset or cached bundle.compact.json
val engine = LinkaverseEngine.fromBundle(bundleJson)
val res = engine.resolveYouVersion("REV 12:17", 59, 116)
```

```rust
// Rust (packages/rust)
let bundle_json = std::fs::read_to_string("bundle.compact.json")?;
let engine = linkaverse::Engine::from_bundle(&bundle_json)?;
let res = engine.resolve_youversion("REV 12:17", 59, 116)?;
```

## Lineage: building on the Copenhagen Alliance spec

Linkaverse builds directly on the [Copenhagen Alliance versification specification](https://github.com/nida-institute/versification) (`nida-institute/versification`, co-authored by UBS, Tyndale House, YouVersion, GBI, and SIL) rather than replacing it, and cross-checks it against [STEPBible TVTMS](https://github.com/STEPBible/STEPBible-Data/tree/master/Versification). The Copenhagen Alliance repo remains the shared interchange standard for the seven textbook schemes. Linkaverse extends that foundation in five ways:

- **Audited patches to the seven base schemes.** `tools/audit_upstream.py` checks every upstream rule mechanically; 64 cited patch files under `data/patches/` repair out-of-bounds coordinates, duplicate rules, dropped Psalm headings, `FB 52696` `2ES`/`EZA` unification, and missing NT differences.
- **Per-Bible translation profiles.** Rather than stopping at seven textbook `.vrs` files, Linkaverse profiles individual editions with their actual canons, printed verse bridges, critical-text omissions, and hybrid chapter boundaries.
- **Typed, multi-hop resolution with honest abstention.** Beyond flat `A -> B` pairs, Linkaverse resolves ranges, cross-chapter spans, and subverse parts (`NEH 10:2a`, `PSA 93:1b-1c`), returning explicit statuses (`exact`, `renumbered`, `split`, `merged`, `partial`, `absent_textual_variant`, `absent_canon`, `unmapped`), omission fallback anchors, and `linkaverse:v1` URIs. See [`docs/abstention-policy.md`](docs/abstention-policy.md).
- **Zero-dependency SDKs and shared conformance suite.** Six language runtimes are tested against the same conformance vectors and compact v2 wire format in CI.
- **Verification tooling, scholarly dispute registry, and interactive explorer.** Automated structure checks, a dual-model chapter verification workflow that never commits Scripture text, an append-only scholarly dispute registry (`docs/DISPUTES.md`), and the [Linkaverse Atlas](https://bdhyv.github.io/linkaverse/) web explorer.

See [`docs/prior-art.md`](docs/prior-art.md) for the full comparison across Paratext `.vrs`, `ubsicap/versification_json`, Copenhagen Alliance, TVTMS, SWORD, and existing libraries.

## Current coverage

- **7 compiled base schemes:** Patched from 64 cited files under `data/patches/`, with [zero failures across 82,907 checked round trips](docs/audits/resolver-invariants.md). The [dispute registry](docs/DISPUTES.md) tracks 60 closed decisions and two open questions.
- **1,490 translation profiles (`registry/profiles/`):** 1,480 YouVersion Platform Bibles (1,475 public catalog editions plus KJV 1, ESV 59, NKJV 114, NLT 116, and RVR1960 149 prepared for BYOL) across 1,250+ languages, plus 10 curated public-domain editions, clustered by structural fingerprint (`docs/audits/yvp-fingerprint-clusters.md`), with zero Scripture text committed.
- **1,245 conformance vectors:** All six SDKs run the shared cases. In addition, the five bundle readers compare [32,390 catalog probes](docs/audits/resolver-invariants.md#cross-sdk-checks-2026-12-24) and 1,480 numeric IDs against Python in full v1 and compact v2 modes.
- **Interactive web explorer ([Linkaverse Atlas](https://bdhyv.github.io/linkaverse/)):** Test single verses, ranges, and `linkaverse:v1` URIs across all 7 schemes and 1,490 profiles in the browser, with optional client-side YouVersion Platform API verse preview.

## Quick start

```bash
# 1. Validate everything and run Python tests + conformance suite (zero external deps)
python3 tools/validate_repo.py

# 2. Resolve references from the CLI
PYTHONPATH=packages/python python3 -m linkaverse map "PSA 22:31" --from eng --to lxx --json
PYTHONPATH=packages/python python3 -m linkaverse map "MAT 18:11" --from kjv-1769 --to niv-2011 --json

# 3. Build the ~78 KB gzipped compact v2 bundle for mobile, web, and edge SDKs
python3 tools/build_bundle.py --compact --out bundle.compact.json

# 4. Refresh an existing edition into .cache/yvp/drafts/ without replacing reviewed rules
# Supply YVP_APP_KEY via the environment.
python3 tools/yvp/extract_profile.py --bible-id 93 --probe-omissions

# 5. Fetch a transient chapter comparison pair into .cache/ for LLM alignment
YVP_APP_KEY=... python3 tools/yvp/fetch_chapter_pair.py --target-id 93 --anchor-id 3034 --book PSA --chapters 51 --out .cache/swarm/pairs/yvp-93-PSA-51.json

# 6. Recompile schemes after adding a patch under data/patches/
python3 tools/compile_schemes.py
```

## Repository layout

- [`AGENTS.md`](AGENTS.md): Operating contract and onboarding guide for AI agents.
- [`CONTRIBUTING.md`](CONTRIBUTING.md): Contribution workflow for humans and agents.
- [`work/OPEN_TASKS.md`](work/OPEN_TASKS.md): Atomic, parallel-safe task menu ready to claim.
- [`docs/`](docs/): Problem statement, prior art, architecture, compact bundle spec, abstention policy, swarm verification design, roadmap, dispute index, and upstream audit reports.
- [`spec/`](spec/): JSON Schema 2020-12 definitions, `linkaverse:v1` URI format (`spec/link-format.md`), and dispute governance policy.
- [`data/patches/`](data/patches/): Surgical, cited fixes to upstream schemes.
- [`data/compiled/schemes/`](data/compiled/schemes/): Offline-ready compiled schemes generated by `tools/compile_schemes.py`.
- [`registry/profiles/`](registry/profiles/): Copyright-free per-Bible structural profiles (zero Scripture text).
- [`conformance/v1/`](conformance/v1/): Language-agnostic JSON test vectors.
- [`packages/python/`](packages/python/): Zero-dependency Python reference resolver, CLI, and test suite.
- [`packages/ts/`](packages/ts/): Zero-dependency TypeScript / JavaScript resolver (`@linkaverse/core`).
- [`packages/rust/`](packages/rust/README.md): Zero-dependency Rust crate supporting full v1 and compact v2 bundles.
- [`packages/swift/`](packages/swift/README.md): Zero-dependency Swift 5.9+ package (Apple platforms & Linux) supporting full v1 and compact v2 bundles.
- [`packages/kotlin/`](packages/kotlin/README.md): Zero-dependency Kotlin JVM / Android library supporting full v1 and compact v2 bundles.
- [`web/`](web/): Static Linkaverse Atlas explorer, browser engine (`web/engine.js`), compact bundle codec, and packed bundle (`web/bundle.json`).
- [`tools/`](tools/): Upstream auditors, scheme compiler, bundle builder, repository gatekeeper, invariant checker, and swarm verification tools.

## License

Code and schemas in this repository are licensed under the [Apache License 2.0](LICENSE). Ingested upstream datasets retain their original open licenses (CC BY 4.0, CC BY-SA 4.0, MIT) and are attributed in source metadata.
