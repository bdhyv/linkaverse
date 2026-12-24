package org.linkaverse

import java.nio.file.Files
import java.nio.file.Path
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class LinkaverseTest {
    private val repoRoot: Path = Path.of("").toAbsolutePath().normalize().let { cwd ->
        if (Files.exists(cwd.resolve("web/bundle.json"))) cwd else cwd.parent.parent
    }

    private fun runConformance(engine: LinkaverseEngine, compare: LinkaverseEngine? = null): Int {
        val suiteDir = repoRoot.resolve("conformance/v1")
        val files = Files.list(suiteDir).use { stream ->
            stream.filter { it.toString().endsWith(".json") }.sorted().toList()
        }
        var count = 0
        for (file in files) {
            val suite = JsonParser.parse(Files.readString(file))
            for (c in suite.get("cases").asArray("cases")) {
                val id = c.get("id").asText("id")
                val srcRef = c.get("sourceRef").asText("sourceRef")
                val src = c.get("source").asText("source")
                val dst = c.get("target").asText("target")
                val exp = c.get("expected")

                val res = engine.resolve(srcRef, src, dst)
                assertEquals(exp.get("status").asText("status"), res.status.wireValue, "status mismatch: $id")
                val expectedTargets = exp.get("targets").asArray("targets").map { it.asText("target") }
                assertEquals(expectedTargets, res.targets, "targets mismatch: $id")

                val expObj = exp.asObject("expected")
                if ("fallbackRef" in expObj) {
                    val refVal = expObj["fallbackRef"]!!
                    if (refVal is JsonValue.Null) {
                        assertNull(res.fallback, "expected null fallback: $id")
                    } else {
                        assertEquals(refVal.asText("fallbackRef"), res.fallback?.ref, "fallbackRef mismatch: $id")
                    }
                }
                exp.opt("fallback")?.let { fb ->
                    assertNotNull(res.fallback, "missing fallback: $id")
                    assertEquals(fb.get("ref").asText("fallback.ref"), res.fallback?.ref, "fallback.ref mismatch: $id")
                    fb.opt("inFootnote")?.let { fn ->
                        assertEquals(fn.asBoolean("inFootnote"), res.fallback?.inFootnote, "inFootnote mismatch: $id")
                    }
                }
                if (compare != null) {
                    val refRes = compare.resolve(srcRef, src, dst)
                    assertEquals(refRes.status, res.status, "v2 parity status: $id")
                    assertEquals(refRes.targets, res.targets, "v2 parity targets: $id")
                    assertEquals(refRes.fallback, res.fallback, "v2 parity fallback: $id")
                    assertEquals(refRes.hops, res.hops, "v2 parity hops: $id")
                }
                count++
            }
        }
        assertTrue(count > 500, "Expected >500 conformance vectors, ran $count")
        return count
    }

    @Test
    fun entireV1ConformanceSuite() {
        val engine = LinkaverseEngine.fromBundle(Files.readString(repoRoot.resolve("web/bundle.json")))
        val count = runConformance(engine)
        println("Kotlin v1 conformance passed: $count vectors across ${engine.availableIds().size} catalog IDs")
    }

    private fun checkCatalog(engines: List<LinkaverseEngine>) {
        val proc = ProcessBuilder("python3", repoRoot.resolve("tools/sdk_probes.py").toString())
            .redirectError(ProcessBuilder.Redirect.INHERIT).start()
        val output = proc.inputStream.bufferedReader().use { it.readText() }
        assertEquals(0, proc.waitFor(), "tools/sdk_probes.py failed")
        val corpus = JsonParser.parse(output)
        val aliases = corpus.get("aliases").asObject("aliases")
        val cases = corpus.get("cases").asArray("cases")
        assertTrue(cases.isNotEmpty())
        for ((id, profile) in aliases) {
            for (engine in engines) {
                assertEquals(profile.asText(), engine.profileIdForYouVersion(id.toInt()))
            }
        }
        for (c in cases) {
            val source = c.get("source").asText()
            val ref = c.get("sourceRef").asText()
            val target = c.get("target").asText()
            val status = c.get("status").asText()
            val expected = Resolution(
                source, ref, target, ResolutionStatus.entries.single { it.wireValue == status },
                c.get("targets").asArray().map { it.asText() },
                c.get("hops").asArray().map {
                    Hop(it.get("from").asText(), it.get("to").asText(), it.get("ref").asText())
                },
                c.opt("fallback")?.let {
                    Fallback(it.get("ref").asText(), it.get("kind").asText(), it.get("inFootnote").asBoolean())
                },
            )
            for (engine in engines) {
                assertEquals(expected, engine.resolve(ref, source, target).copy(note = null))
            }
        }
        println("Kotlin catalog parity: ${cases.size} probes, ${aliases.size} numeric IDs")
    }

    @Test
    fun entireV2CompactConformanceSuite() {
        val tmp = Files.createTempFile("linkaverse-kotlin-compact-", ".json")
        try {
            val proc = ProcessBuilder(
                "python3",
                repoRoot.resolve("tools/build_bundle.py").toString(),
                "--compact",
                "--out",
                tmp.toString(),
            ).redirectErrorStream(true).start()
            val output = proc.inputStream.bufferedReader().readText()
            assertEquals(0, proc.waitFor(), "tools/build_bundle.py --compact failed: $output")

            val compactJson = Files.readString(tmp)
            val fullJson = Files.readString(repoRoot.resolve("web/bundle.json"))
            val full = LinkaverseEngine.fromBundle(fullJson)
            val compact = LinkaverseEngine.fromBundle(compactJson)

            assertEquals(full.availableIds(), compact.availableIds())
            for (eng in listOf(full, compact)) {
                assertEquals("yvp-59-esv", eng.profileIdForYouVersion(59))
                assertEquals("yvp-116-nlt", eng.profileIdForYouVersion(116))
                assertEquals("yvp-111-niv11", eng.profileIdForYouVersion(111))
                assertEquals("yvp-93-lsg", eng.profileIdForYouVersion(93))
                assertEquals("yvp-3034-bsb", eng.profileIdForYouVersion(3034))
                assertNull(eng.profileIdForYouVersion(0))
                assertNull(eng.profileIdForYouVersion(-1))
                assertNull(eng.profileIdForYouVersion(999999))

                val rev = eng.resolveYouVersion("REV 12:17", 59, 116)
                assertEquals(ResolutionStatus.SPLIT, rev.status)
                assertEquals(listOf("REV 12:17-18"), rev.targets)

                val mat = eng.resolveYouVersion("MAT 12:47", 116, 59)
                assertEquals(ResolutionStatus.ABSENT_TEXTUAL_VARIANT, mat.status)
                assertEquals(emptyList(), mat.targets)
                assertEquals("MAT 12:46-48", mat.fallback?.ref)
                assertEquals(true, mat.fallback?.inFootnote)

                val num = eng.resolveYouVersion("NUM 1:20", 59, 116)
                assertEquals(ResolutionStatus.MERGED, num.status)
                assertEquals(listOf("NUM 1:20-21"), num.targets)

                assertFailsWith<LinkaverseException> { eng.resolveYouVersion("JHN 3:16", 999999, 116) }
                assertFailsWith<LinkaverseException> { eng.resolveYouVersion("JHN 3:16", 59, 0) }
            }
            val count = runConformance(compact, compare = full)
            checkCatalog(listOf(full, compact))
            println("Kotlin v2 compact conformance passed: $count vectors with exact v1 parity (${compactJson.length} bytes)")
        } finally {
            Files.deleteIfExists(tmp)
        }
    }

    @Test
    fun passageLinkCodecSpec() {
        val withTarget = PassageLink(source = "kjv-1769", sourceRef = "MAT 18:11", target = "niv-2011")
        val uri = LinkCodec.formatUri(withTarget)
        assertEquals("linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011", uri)
        assertEquals(withTarget, LinkCodec.parseUri(uri))
        assertEquals(withTarget, LinkCodec.parseUri("LINKAVERSE:v1/kjv-1769/MAT%2018%3A11?target=niv-2011"))

        val withoutTarget = PassageLink(source = "org", sourceRef = "GEN 31:55-32:2")
        val uri2 = LinkCodec.formatUri(withoutTarget)
        assertEquals("linkaverse:v1/org/GEN%2031%3A55-32%3A2", uri2)
        assertEquals(withoutTarget, LinkCodec.parseUri(uri2))

        val jsonLink = LinkCodec.parseJson("""{"version":1,"source":"kjv-1769","sourceRef":"PSA 51:0","target":"eng"}""")
        assertEquals(PassageLink(source = "kjv-1769", sourceRef = "PSA 51:0", target = "eng"), jsonLink)

        for (badUri in listOf(
            "",
            "http:v1/eng/JHN%203%3A16",
            "linkaverse://host/v1/eng/JHN%203%3A16",
            "linkaverse:v2/eng/JHN%203%3A16",
            "linkaverse:v1/eng/JHN%203%3A16#frag",
            "linkaverse:v1/eng/JHN%203%3A16?",
            "linkaverse:v1/eng/JHN%203%3A16?target=",
            "linkaverse:v1/eng/JHN%203%3A16?target=org&target=vul",
            "linkaverse:v1/eng/JHN%203%3A16?foo=bar",
            "linkaverse:v1/eng/JHN%203%3A16%ZZ",
            "linkaverse:v1/ENG/JHN%203%3A16",
            "linkaverse:v1/eng/GEN%201%3A1-1%3A2",
        )) {
            assertFailsWith<LinkaverseException>("should reject URI: $badUri") { LinkCodec.parseUri(badUri) }
        }

        for (badJson in listOf(
            """{"version":2,"source":"eng","sourceRef":"JHN 3:16"}""",
            """{"version":true,"source":"eng","sourceRef":"JHN 3:16"}""",
            """{"version":1,"source":"eng","sourceRef":"JHN 3:16","target":null}""",
            """{"version":1,"source":"eng","sourceRef":"JHN 3:16","target":""}""",
            """{"version":1,"source":"eng","sourceRef":"JHN 3:16","extra":1}""",
        )) {
            assertFailsWith<LinkaverseException>("should reject JSON: $badJson") { LinkCodec.parseJson(badJson) }
        }
    }

    @Test
    fun validationCompactV2AndErrors() {
        val compact = """
        {
          "bundleVersion": "2.0.0",
          "tables": {
            "chapters": [[36, 52, 56], [36, 52, 56]],
            "rules": [
              ["EZA", 1, 1, 36, 2, 0, "cross_book", "2ES"],
              ["PSA", 2, 1, 5, -1, 1, "parallel_range"],
              ["GEN 1:1", "GEN 1:1a", "partial"]
            ],
            "canons": [
              {"type": "custom", "books": ["EZA"]},
              {"type": "custom", "books": ["2ES", "PSA", "GEN"]}
            ],
            "overrides": [[1, 36]],
            "mvo": [{"EZA": 0}],
            "bridgeRefs": ["EZA 1:1-2"],
            "br": [[0]],
            "om": [[{"ref": "2ES 3:36", "reason": "textual_variant", "fallbackAnchor": "2ES 3:35", "inFootnote": true}]],
            "mo": [[0]],
            "um": [["GEN 1:2"]]
          },
          "schemes": {
            "org": {"name": "Original", "basedOn": null, "maxVerses": {"2ES": 0, "PSA": 0, "GEN": 0}, "mappings": []},
            "eth": {"name": "Ethiopic", "basedOn": "org", "maxVerses": {"EZA": 1, "GEN": 1, "PSA": 1}, "mappings": [0], "um": ["GEN 2", ["PSA 3", "parent"]]}
          },
          "profiles": {
            "p_eth": {"base": "eth", "abbr": "ETH", "lang": "amh", "canon": 0, "mvo": 0, "br": 0},
            "p_org": {"base": "org", "abbr": "ORG", "lang": "eng", "canon": 1, "om": 0, "um": 0}
          }
        }
        """.trimIndent()

        val engine = LinkaverseEngine.fromBundle(compact)
        val r = engine.resolve("EZA 1:1", "p_eth", "p_org")
        assertEquals(ResolutionStatus.RENUMBERED, r.status)
        assertEquals(listOf("2ES 3:1"), r.targets)
        assertEquals(3, r.hops.size)

        val br = engine.resolve("2ES 3:1", "p_org", "p_eth")
        assertEquals(ResolutionStatus.MERGED, br.status)
        assertEquals(listOf("EZA 1:1-2"), br.targets)

        val om = engine.resolve("EZA 1:36", "p_eth", "p_org")
        assertEquals(ResolutionStatus.ABSENT_TEXTUAL_VARIANT, om.status)
        assertEquals("2ES 3:35", om.fallback?.ref)
        assertEquals(true, om.fallback?.inFootnote)

        assertEquals(ResolutionStatus.UNMAPPED, engine.resolve("GEN 1:2", "org", "p_org").status)
        assertEquals(ResolutionStatus.UNMAPPED, engine.resolve("GEN 2:1", "eth", "org").status)
        assertEquals(ResolutionStatus.UNMAPPED, engine.resolve("PSA 3:1", "org", "eth").status)

        assertFailsWith<LinkaverseException> { engine.resolve("EZA 1:5-1", "p_eth", "p_org") }
        assertFailsWith<LinkaverseException> { engine.resolve("EZA 1:1", "missing", "p_org") }
        assertFailsWith<LinkaverseException> { LinkaverseEngine.fromBundle(compact.replace("2.0.0", "3.0.0")) }
        assertFailsWith<LinkaverseException> { LinkaverseEngine.fromBundle(compact.replace("\"canon\": 0", "\"canon\": 99")) }
        assertFailsWith<LinkaverseException> { LinkaverseEngine.fromBundle(compact.replace("[[1, 36]]", "[[1, 36, 2]]")) }
        assertFailsWith<LinkaverseException> { LinkaverseEngine.fromBundle(compact.replace("\"basedOn\": null", "\"basedOn\": \"org\"")) }

        // Compact v2 explicit ext: null suppresses yvp-<id>- inference, while omitted ext infers it
        val withYvp = compact.replace(
            """"p_eth": {"base": "eth", "abbr": "ETH", "lang": "amh", "canon": 0, "mvo": 0, "br": 0},""",
            """"yvp-777-eth": {"base": "eth", "abbr": "ETH", "lang": "amh", "canon": 0, "mvo": 0, "br": 0},
            "yvp-888-null": {"base": "eth", "abbr": "NUL", "lang": "amh", "canon": 0, "ext": null},""",
        )
        val yvpEngine = LinkaverseEngine.fromBundle(withYvp)
        assertEquals("yvp-777-eth", yvpEngine.profileIdForYouVersion(777))
        assertNull(yvpEngine.profileIdForYouVersion(888))
    }
}
