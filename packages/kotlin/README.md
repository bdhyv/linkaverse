# Linkaverse for Kotlin (JVM / Android)

Zero-dependency Kotlin library (Kotlin 2.0+, JVM 17+ / Android compatible, Kotlin stdlib only at runtime) for offline Bible reference resolution across versification schemes and translation profiles, plus `linkaverse:v1` URI and JSON link encoding/decoding.

Load either the full v1 bundle (`1.0.0`) or the delta-encoded compact v2 bundle (`2.0.0`) once and reuse `LinkaverseEngine` safely across threads.

## Usage

```kotlin
import java.nio.file.Files
import java.nio.file.Path
import org.linkaverse.LinkCodec
import org.linkaverse.LinkaverseEngine
import org.linkaverse.ResolutionStatus

val json = Files.readString(Path.of("web/bundle.json"))
val engine = LinkaverseEngine.fromBundle(json)

val result = engine.resolve("REV 13:1", "yvp-111-niv11", "org")
check(result.status == ResolutionStatus.SPLIT)
check(result.targets == listOf("REV 12:18", "REV 13:1"))

val link = LinkCodec.parseUri("linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011")
val resolved = engine.resolve(link.sourceRef, link.source, link.target ?: link.source)
```

## Running the Conformance Suite

From the repository root:

```sh
gradle -p packages/kotlin test --no-daemon
```

The test suite runs every `conformance/v1/*.json` vector against both `web/bundle.json` (v1) and a freshly built compact v2 bundle (`tools/build_bundle.py --compact`), verifying exact parity across all statuses, target spans, fallbacks, and hop traces.
