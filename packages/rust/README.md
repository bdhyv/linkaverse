# Linkaverse for Rust

Load either the full v1 bundle (`1.0.0`) or the delta-encoded compact v2 bundle (`2.0.0`) once and reuse the engine for offline lookups. The crate uses only the Rust standard library. From a checkout, add `linkaverse = { path = "packages/rust" }` to your Cargo dependencies, adjusting the path for your project.

```rust
use linkaverse::{Engine, Status};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let data = std::fs::read_to_string("web/bundle.json")?;
    let engine = Engine::from_bundle(&data)?;
    let result = engine.resolve("REV 13:1", "yvp-111-niv11", "org")?;
    assert_eq!(result.status, Status::Split);
    assert_eq!(result.targets, ["REV 12:18", "REV 13:1"]);
    Ok(())
}
```

`resolve(reference, source_id, target_id)` accepts USFM book IDs, verse parts and same-book ranges. Its result includes the normalized source reference, status, target spans, hop trace, and any fallback or mapping note. Malformed references and unknown IDs return an error. Use `available_ids()` for the catalog supplied at load time.

The crate also ships the `spec/link-format.md` passage-link URI and JSON envelope codec (`PassageLink`, `parse_link_uri`, `format_link_uri`, `parse_link_json`, `format_link_json`).

Run the complete conformance suite from the repository root:

```sh
cargo test --offline --locked --manifest-path packages/rust/Cargo.toml -- --nocapture
```

The suite reads the current `web/bundle.json`, also builds and verifies a compact v2 bundle via `tools/build_bundle.py --compact`, and discovers every `conformance/v1/*.json` file. Use `python3 tools/build_bundle.py` (or `--compact`) to rebuild bundles from the registry.
