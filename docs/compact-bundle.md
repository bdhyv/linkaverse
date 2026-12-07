# Compact resolver bundle

Run `python3 tools/build_bundle.py --compact` to build `web/bundle.compact.json`. Use `--out PATH` to select a destination and `--check` to compare an existing file byte for byte. The Pages deployment builds this file alongside the original `bundle.json`. With the current catalog the compact file contains seven schemes and 1,490 translation profiles in about 78 KiB gzipped. The size refers to resolver data transferred with gzip compression.

Pass the parsed JSON to the runtime:

```js
const bundle = await (await fetch("./bundle.compact.json")).json();
const engine = new LinkaverseBundleEngine(bundle); // web/engine.js
const result = engine.resolve("REV 13:1", "yvp-111-niv11", "org");
```

The TypeScript package (`LinkaverseEngine.fromBundle`), browser runtime (`web/engine.js`), Rust crate (`Engine::from_bundle`), Swift package (`LinkaverseEngine(bundleData:)`), and Kotlin library (`LinkaverseEngine.fromBundle`) all accept both the compact v2 format (`2.0.0`) and the original v1 packed format (`1.0.0`) transparently. Use the original bundle when you need catalog display names, fingerprints, and prose notes. Compact results retain exact parity on status, precise target spans, fallback metadata, and hop traces (~78 KB gzipped across all 7 schemes and 1,490 profiles).

## Wire version 2.0.0

The `schemes` and `profiles` objects are keyed by their original IDs. Integer indexes refer to zero-based entries in the named arrays under `tables`.

- A rule is either `[book, chapter, vs, ve, co, vo, kind, targetBook?]` or `[sourceRef, targetRef, kind]`. The first form encodes a same-chapter whole-verse interval. Add `co` to its chapter and `vo` to both inclusive endpoints to obtain the target. An omitted target book means the source book. The literal form preserves subverses, cross-chapter spans, splits and merges. Ordered rule lists preserve the resolver’s existing precedence.
- Scheme chapter counts reference `chapters`. Scheme mappings and profile mapping lists reference `rules`. Each profile references its canon in `canons`. Optional `mvo`, `mo`, `br` and `om` fields reference their respective tables. Bridge lists contain indices into `bridgeRefs`.
- Each book in a chapter override map references an `overrides` array of alternating chapter deltas and absolute verse maxima. Start the chapter accumulator at zero. An explicit maximum of zero is data.
- Profiles retain the base scheme, abbreviation, language and external IDs. A matching YouVersion numeric ID is derived from the registry ID. Registry files remain the source for audit provenance and display metadata.
