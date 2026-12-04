package org.linkaverse

internal sealed class JsonValue {
    data object Null : JsonValue()
    data class Bool(val value: Boolean) : JsonValue()
    data class Number(val raw: String) : JsonValue()
    data class Str(val value: String) : JsonValue()
    data class Arr(val items: List<JsonValue>) : JsonValue()
    data class Obj(val entries: Map<String, JsonValue>) : JsonValue()

    fun asObject(label: String = "object"): Map<String, JsonValue> =
        (this as? Obj)?.entries ?: throw LinkaverseException("expected JSON object for $label")

    fun asArray(label: String = "array"): List<JsonValue> =
        (this as? Arr)?.items ?: throw LinkaverseException("expected JSON array for $label")

    fun asText(label: String = "string"): String =
        (this as? Str)?.value ?: throw LinkaverseException("expected JSON string for $label")

    fun asBoolean(label: String = "boolean"): Boolean =
        (this as? Bool)?.value ?: throw LinkaverseException("expected JSON boolean for $label")

    fun asInt(label: String = "integer"): Int {
        val raw = (this as? Number)?.raw ?: throw LinkaverseException("expected integer for $label")
        return raw.toIntOrNull() ?: throw LinkaverseException("invalid integer for $label: $raw")
    }

    fun asNonNegativeInt(label: String = "integer"): Int {
        val v = asInt(label)
        if (v < 0) throw LinkaverseException("expected non-negative integer for $label")
        return v
    }

    fun get(key: String): JsonValue =
        asObject()[key] ?: throw LinkaverseException("missing field $key")

    fun opt(key: String): JsonValue? {
        val v = asObject()[key] ?: return null
        return if (v is Null) null else v
    }

    fun list(key: String): List<JsonValue> = opt(key)?.asArray(key) ?: emptyList()

    fun optString(key: String): String? = opt(key)?.asText(key)
}

internal object JsonParser {
    fun parse(input: String): JsonValue {
        val reader = Reader(input)
        val value = reader.parseValue(0)
        reader.skipSpace()
        if (reader.pos != input.length) {
            throw LinkaverseException("trailing JSON input")
        }
        return value
    }

    private class Reader(private val src: String) {
        var pos: Int = 0

        fun skipSpace() {
            while (pos < src.length) {
                when (src[pos]) {
                    ' ', '\n', '\r', '\t' -> pos++
                    else -> return
                }
            }
        }

        private fun consume(literal: String): Boolean {
            if (src.startsWith(literal, pos)) {
                pos += literal.length
                return true
            }
            return false
        }

        private fun expect(ch: Char) {
            if (pos >= src.length || src[pos] != ch) {
                throw LinkaverseException("expected '$ch'")
            }
            pos++
        }

        fun parseValue(depth: Int): JsonValue {
            if (depth > 128) throw LinkaverseException("JSON nesting too deep")
            skipSpace()
            if (pos >= src.length) throw LinkaverseException("unexpected end of JSON")
            return when (src[pos]) {
                'n' -> {
                    if (!consume("null")) throw LinkaverseException("invalid literal")
                    JsonValue.Null
                }
                't' -> {
                    if (!consume("true")) throw LinkaverseException("invalid literal")
                    JsonValue.Bool(true)
                }
                'f' -> {
                    if (!consume("false")) throw LinkaverseException("invalid literal")
                    JsonValue.Bool(false)
                }
                '"' -> JsonValue.Str(parseString())
                '[' -> parseArray(depth)
                '{' -> parseObject(depth)
                else -> parseNumber()
            }
        }

        private fun parseArray(depth: Int): JsonValue {
            pos++
            val items = ArrayList<JsonValue>()
            skipSpace()
            if (pos < src.length && src[pos] == ']') {
                pos++
                return JsonValue.Arr(items)
            }
            while (true) {
                items.add(parseValue(depth + 1))
                skipSpace()
                if (pos >= src.length) throw LinkaverseException("unterminated JSON array")
                if (src[pos] == ']') {
                    pos++
                    return JsonValue.Arr(items)
                }
                expect(',')
            }
        }

        private fun parseObject(depth: Int): JsonValue {
            pos++
            val map = LinkedHashMap<String, JsonValue>()
            skipSpace()
            if (pos < src.length && src[pos] == '}') {
                pos++
                return JsonValue.Obj(map)
            }
            while (true) {
                skipSpace()
                val key = parseString()
                skipSpace()
                expect(':')
                val v = parseValue(depth + 1)
                if (map.put(key, v) != null) {
                    throw LinkaverseException("duplicate JSON key: $key")
                }
                skipSpace()
                if (pos >= src.length) throw LinkaverseException("unterminated JSON object")
                if (src[pos] == '}') {
                    pos++
                    return JsonValue.Obj(map)
                }
                expect(',')
            }
        }

        private fun parseDigits() {
            val start = pos
            while (pos < src.length && src[pos] in '0'..'9') {
                pos++
            }
            if (pos == start) throw LinkaverseException("expected JSON digit")
        }

        private fun parseNumber(): JsonValue {
            val start = pos
            if (pos < src.length && src[pos] == '-') pos++
            if (pos < src.length && src[pos] == '0') {
                pos++
            } else {
                parseDigits()
            }
            if (pos < src.length && src[pos] == '.') {
                pos++
                parseDigits()
            }
            if (pos < src.length && (src[pos] == 'e' || src[pos] == 'E')) {
                pos++
                if (pos < src.length && (src[pos] == '+' || src[pos] == '-')) pos++
                parseDigits()
            }
            return JsonValue.Number(src.substring(start, pos))
        }

        private fun parseHex4(): Int {
            if (pos + 4 > src.length) throw LinkaverseException("truncated unicode escape")
            var value = 0
            repeat(4) {
                val c = src[pos++]
                val digit = when (c) {
                    in '0'..'9' -> c - '0'
                    in 'A'..'F' -> c - 'A' + 10
                    in 'a'..'f' -> c - 'a' + 10
                    else -> throw LinkaverseException("invalid unicode escape")
                }
                value = (value shl 4) or digit
            }
            return value
        }

        private fun parseString(): String {
            expect('"')
            val sb = StringBuilder()
            while (pos < src.length) {
                val start = pos
                while (pos < src.length) {
                    val c = src[pos]
                    if (c == '"' || c == '\\' || c.code < 32) break
                    pos++
                }
                if (pos > start) sb.append(src, start, pos)
                if (pos >= src.length) throw LinkaverseException("unterminated JSON string")
                val c = src[pos]
                if (c == '"') {
                    pos++
                    return sb.toString()
                }
                if (c != '\\') throw LinkaverseException("unescaped control character in JSON string")
                pos++
                if (pos >= src.length) throw LinkaverseException("truncated JSON escape")
                when (val esc = src[pos++]) {
                    '"' -> sb.append('"')
                    '\\' -> sb.append('\\')
                    '/' -> sb.append('/')
                    'b' -> sb.append('\b')
                    'f' -> sb.append('\u000C')
                    'n' -> sb.append('\n')
                    'r' -> sb.append('\r')
                    't' -> sb.append('\t')
                    'u' -> {
                        val first = parseHex4()
                        if (first in 0xD800..0xDBFF) {
                            expect('\\')
                            expect('u')
                            val second = parseHex4()
                            if (second !in 0xDC00..0xDFFF) {
                                throw LinkaverseException("invalid low surrogate")
                            }
                            sb.append(first.toChar())
                            sb.append(second.toChar())
                        } else if (first in 0xDC00..0xDFFF) {
                            throw LinkaverseException("unpaired low surrogate")
                        } else {
                            sb.append(first.toChar())
                        }
                    }
                    else -> throw LinkaverseException("unknown JSON escape: \\$esc")
                }
            }
            throw LinkaverseException("unterminated JSON string")
        }
    }
}
