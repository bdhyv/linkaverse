# Linkaverse for Swift

Zero-dependency Swift package (Swift 5.9+, Apple platforms & Linux) for offline Bible reference resolution across versification schemes and translation profiles, plus `linkaverse:v1` URI and JSON link encoding/decoding.

Load either the full v1 bundle (`1.0.0`) or the delta-encoded compact v2 bundle (`2.0.0`) once and reuse `LinkaverseEngine` safely across concurrent tasks (`Sendable`).

## Usage

```swift
import Foundation
import Linkaverse

let data = try Data(contentsOf: URL(fileURLWithPath: "web/bundle.json"))
let engine = try LinkaverseEngine(bundleData: data)

let result = try engine.resolve("REV 13:1", from: "yvp-111-niv11", to: "org")
assert(result.status == .split)
assert(result.targets == ["REV 12:18", "REV 13:1"])

let link = try PassageLink.parseURI("linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011")
let resolved = try engine.resolve(link.sourceRef, from: link.source, to: link.target ?? link.source)
```

## Running the Conformance Suite

From `packages/swift`:

```sh
swift test
```

The test suite runs every `conformance/v1/*.json` vector against both `web/bundle.json` (v1) and a freshly built compact v2 bundle (`tools/build_bundle.py --compact`), verifying exact parity across all statuses, target spans, fallbacks, and hop traces.
