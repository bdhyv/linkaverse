package org.linkaverse

import java.io.ByteArrayOutputStream
import java.nio.ByteBuffer
import java.nio.charset.CharacterCodingException
import java.nio.charset.CodingErrorAction
import java.nio.charset.StandardCharsets

/** Linkaverse v1 passage link URI and JSON codec (`spec/link-format.md`). */
object LinkCodec {
    private val HEX = "0123456789ABCDEF".toCharArray()
    private val ALLOWED_FIELDS = setOf("version", "source", "sourceRef", "target")

    /** Format as a canonical `linkaverse:v1/<source>/<sourceRef>[?target=<target>]` URI. */
    fun formatUri(link: PassageLink): String {
        if (link.version != 1) {
            throw LinkaverseException("unsupported link version: ${link.version}")
        }
        val valid = validate(link.source, link.sourceRef, link.target)
        val base = "linkaverse:v1/${encodeRfc3986(valid.source)}/${encodeRfc3986(valid.sourceRef)}"
        return if (valid.target != null) "$base?target=${encodeRfc3986(valid.target)}" else base
    }

    /** Parse and validate a `linkaverse:v1` URI. */
    fun parseUri(uri: String): PassageLink {
        if (uri.isEmpty()) throw LinkaverseException("URI must be non-empty")
        if ('#' in uri) throw LinkaverseException("fragment identifiers are not allowed in linkaverse v1 URIs")
        val colon = uri.indexOf(':')
        if (colon <= 0) throw LinkaverseException("missing URI scheme")
        val scheme = uri.substring(0, colon)
        if (!scheme.equals("linkaverse", ignoreCase = true)) {
            throw LinkaverseException("unsupported URI scheme: $scheme")
        }
        val rest = uri.substring(colon + 1)
        if (rest.startsWith("//")) {
            throw LinkaverseException("authority component is not allowed in linkaverse v1 URIs")
        }

        val qIdx = rest.indexOf('?')
        val pathPart = if (qIdx >= 0) rest.substring(0, qIdx) else rest
        val queryPart = if (qIdx >= 0) rest.substring(qIdx + 1) else null

        val segments = pathPart.split('/')
        if (segments.size != 3) {
            throw LinkaverseException("expected linkaverse:v1/<source>/<sourceRef>")
        }
        if (segments[0] != "v1") {
            throw LinkaverseException("unsupported link version segment: ${segments[0]}")
        }

        val source = decodePercent(segments[1], "source")
        val sourceRef = decodePercent(segments[2], "sourceRef")

        var target: String? = null
        if (queryPart != null) {
            if (queryPart.isEmpty()) throw LinkaverseException("empty query string is not allowed")
            val seen = HashSet<String>()
            for (pair in queryPart.split('&')) {
                val eq = pair.indexOf('=')
                if (eq < 0) throw LinkaverseException("malformed query parameter: $pair")
                val key = decodePercent(pair.substring(0, eq), "query key")
                if (key != "target") throw LinkaverseException("unknown query parameter: $key")
                if (!seen.add(key)) throw LinkaverseException("repeated query parameter: target")
                val value = decodePercent(pair.substring(eq + 1), "target")
                if (value.isEmpty()) throw LinkaverseException("target query parameter must not be empty")
                target = value
            }
        }

        return validate(source, sourceRef, target)
    }

    /** Parse and validate a `linkaverse:v1` JSON object. */
    fun parseJson(json: String): PassageLink {
        val entries = JsonParser.parse(json).asObject("link payload")
        for (key in entries.keys) {
            if (key !in ALLOWED_FIELDS) {
                throw LinkaverseException("unknown link field: $key")
            }
        }
        val versionVal = entries["version"] ?: throw LinkaverseException("missing version")
        if (versionVal.asInt("version") != 1) {
            throw LinkaverseException("unsupported version")
        }
        val source = entries["source"]?.asText("source")
            ?: throw LinkaverseException("field 'source' is required")
        val sourceRef = entries["sourceRef"]?.asText("sourceRef")
            ?: throw LinkaverseException("field 'sourceRef' is required")

        val target = if ("target" in entries) {
            val rawTarget = entries["target"]
            if (rawTarget !is JsonValue.Str || rawTarget.value.isEmpty()) {
                throw LinkaverseException("target must be omitted rather than null or empty")
            }
            rawTarget.value
        } else {
            null
        }
        return validate(source, sourceRef, target)
    }

    private fun isValidId(id: String): Boolean {
        if (id.isEmpty()) return false
        val first = id[0]
        if (first !in 'a'..'z' && first !in '0'..'9') return false
        return id.all { it in 'a'..'z' || it in '0'..'9' || it == '_' || it == '-' }
    }

    private fun validate(source: String, sourceRef: String, target: String?): PassageLink {
        if (!isValidId(source)) throw LinkaverseException("invalid source ID: $source")
        val normalized = VerseSpan.parse(sourceRef).toString()
        if (normalized != sourceRef) {
            throw LinkaverseException("sourceRef must be normalized (expected $normalized, got $sourceRef)")
        }
        if (target != null && !isValidId(target)) {
            throw LinkaverseException("invalid target ID: $target")
        }
        return PassageLink(version = 1, source = source, sourceRef = sourceRef, target = target)
    }

    private fun isUnreserved(b: Int): Boolean =
        b in 'A'.code..'Z'.code ||
            b in 'a'.code..'z'.code ||
            b in '0'.code..'9'.code ||
            b == '-'.code || b == '.'.code || b == '_'.code || b == '~'.code

    private fun encodeRfc3986(value: String): String {
        val bytes = value.toByteArray(StandardCharsets.UTF_8)
        val sb = StringBuilder(bytes.size)
        for (raw in bytes) {
            val b = raw.toInt() and 0xFF
            if (isUnreserved(b)) {
                sb.append(b.toChar())
            } else {
                sb.append('%')
                sb.append(HEX[b ushr 4])
                sb.append(HEX[b and 0x0F])
            }
        }
        return sb.toString()
    }

    private fun hexDigit(c: Char): Int = when (c) {
        in '0'..'9' -> c - '0'
        in 'A'..'F' -> c - 'A' + 10
        in 'a'..'f' -> c - 'a' + 10
        else -> -1
    }

    private fun decodePercent(raw: String, label: String): String {
        val out = ByteArrayOutputStream(raw.length)
        var i = 0
        while (i < raw.length) {
            val c = raw[i]
            if (c == '%') {
                if (i + 2 >= raw.length) throw LinkaverseException("malformed percent-escape in $label")
                val hi = hexDigit(raw[i + 1])
                val lo = hexDigit(raw[i + 2])
                if (hi < 0 || lo < 0) throw LinkaverseException("malformed percent-escape in $label")
                out.write((hi shl 4) or lo)
                i += 3
            } else {
                val utf8 = c.toString().toByteArray(StandardCharsets.UTF_8)
                out.write(utf8)
                i++
            }
        }
        val decoder = StandardCharsets.UTF_8.newDecoder()
            .onMalformedInput(CodingErrorAction.REPORT)
            .onUnmappableCharacter(CodingErrorAction.REPORT)
        return try {
            decoder.decode(ByteBuffer.wrap(out.toByteArray())).toString()
        } catch (_: CharacterCodingException) {
            throw LinkaverseException("invalid UTF-8 percent-encoding in $label")
        }
    }
}
