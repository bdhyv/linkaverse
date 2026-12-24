# Compact resolver bundle

Run `python3 tools/build_bundle.py --compact` to build `web/bundle.compact.json`. Use `--out PATH` to select a destination and `--check` to compare an existing file byte for byte. The Pages deployment builds this file alongside the original `bundle.json`. The builder reports the catalog counts and raw and gzipped sizes for the current checkout.

Pass the parsed JSON to the runtime:

```js
const bundle = await (await fetch("./bundle.compact.json")).json();
const engine = new LinkaverseBundleEngine(bundle); // web/engine.js
const result = engine.resolve("REV 13:1", "yvp-111-niv11", "org");
```

The TypeScript package (`LinkaverseEngine.fromBundle`), browser runtime (`web/engine.js`), Rust crate (`Engine::from_bundle`), Swift package (`LinkaverseEngine(bundleData:)`), and Kotlin library (`LinkaverseEngine.fromBundle`) all accept both the compact v2 format (`2.0.0`) and the original v1 packed format (`1.0.0`) transparently. Use the original bundle when you need profile display names, fingerprints, and prose notes.

## Verify offline

Run `python3 tools/check_bundle.py` from the repository root. This read-only, Python standard-library check also runs through unit test discovery in `python3 tools/validate_repo.py`. It does not need a local compact file or network access.

1. Check the scheme and profile IDs against the source filenames and require `web/bundle.json` to match a fresh v1 build byte for byte, including metadata and the trailing newline. After an intentional source change, run `python3 tools/build_bundle.py`, review the diff, and rerun the check.
2. Build v2 in memory and independently expand its serialized tables. Compare every scheme and profile against v1, ignoring only profile `name` and `fp`, mapping and unmapped `n`, and omission `note`. Array order, field presence and JSON types matter. Failures identify the first differing path or the row and invalid table reference.

This checks the packed resolver inputs. The runtime conformance suites separately test resolution behavior, including target spans, fallback metadata and hop traces.

## Wire version 2.0.0

The `schemes` and `profiles` objects are keyed by their original IDs. Integer indexes refer to zero-based entries in the named arrays under `tables`.

- A rule is either `[book, chapter, vs, ve, co, vo, kind, targetBook?]` or `[sourceRef, targetRef, kind]`. The first form encodes a same-chapter whole-verse interval. Add `co` to its chapter and `vo` to both inclusive endpoints to obtain the target. An omitted target book means the source book. The literal form preserves subverses, cross-chapter spans, splits, merges and spellings that numeric encoding would change. Ordered rule lists preserve the resolver’s existing precedence.
- Scheme chapter counts reference `chapters`. Scheme mappings and profile mapping lists reference `rules`. Each profile references its canon in `canons`. Optional profile `mvo`, `mo`, `br`, `om` and `um` fields reference their respective tables. Bridge lists contain indices into `bridgeRefs`.
- Unmapped lists are inline on schemes and pooled on profiles. Each entry is a reference string for both directions or `[ref, side]` for `source` or `parent`.
- Each book in a chapter override map references an `overrides` array of alternating chapter deltas and absolute verse maxima. Start the chapter accumulator at zero. Chapter keys must be positive decimal integers without leading zeros. An explicit maximum of zero is data.
- Profiles retain the base scheme, abbreviation, language and external IDs. An absent `ext` on a `yvp-<number>-…` ID implies that numeric YouVersion ID; explicit `null` suppresses inference. An `ext` object is used as given. Registry files remain the source for audit provenance and display metadata.
