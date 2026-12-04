package org.linkaverse

internal typealias MaximaTable = Map<String, IntArray>

internal data class VersePoint(
    val book: String,
    val chapter: Int,
    val verse: Int,
    val part: String,
) : Comparable<VersePoint> {
    val whole: VersePoint
        get() = if (part.isEmpty()) this else copy(part = "")

    override fun toString(): String = "$book $chapter:$verse$part"

    override fun compareTo(other: VersePoint): Int {
        var cmp = book.compareTo(other.book)
        if (cmp != 0) return cmp
        cmp = chapter.compareTo(other.chapter)
        if (cmp != 0) return cmp
        cmp = verse.compareTo(other.verse)
        if (cmp != 0) return cmp
        return part.compareTo(other.part)
    }
}

internal data class VerseSpan(
    val start: VersePoint,
    val end: VersePoint,
) {
    override fun toString(): String {
        if (start == end) return start.toString()
        if (start.chapter != end.chapter) {
            return "$start-${end.chapter}:${end.verse}${end.part}"
        }
        return "$start-${end.verse}${end.part}"
    }

    fun containsMarker(p: VersePoint): Boolean =
        p.book == start.book &&
            p.chapter == start.chapter &&
            p.chapter == end.chapter &&
            p.verse in start.verse..end.verse

    fun expand(maxima: MaximaTable): List<VersePoint> {
        if (start.chapter != end.chapter) {
            val counts = maxima[start.book]
            if (counts == null || counts.size < end.chapter) {
                throw LinkaverseException("missing chapter bounds for $this")
            }
        }
        val points = ArrayList<VersePoint>()
        for (ch in start.chapter..end.chapter) {
            val first = if (ch == start.chapter) start.verse else 1
            val last = if (ch == end.chapter) {
                end.verse
            } else {
                val counts = maxima[start.book]
                if (counts == null || ch - 1 >= counts.size) {
                    throw LinkaverseException("missing chapter bounds for $this")
                }
                counts[ch - 1]
            }
            for (v in first..last) {
                val part = when {
                    ch == start.chapter && v == start.verse -> start.part
                    ch == end.chapter && v == end.verse -> end.part
                    else -> ""
                }
                points.add(VersePoint(start.book, ch, v, part))
            }
        }
        return points
    }

    companion object {
        private fun parseNumber(s: String): Int {
            if (s.isEmpty() || !s.all { it in '0'..'9' }) {
                throw LinkaverseException("invalid coordinate number: $s")
            }
            return s.toIntOrNull() ?: throw LinkaverseException("invalid coordinate number: $s")
        }

        fun parse(raw: String): VerseSpan {
            val trimmed = raw.trim()
            val spaceIdx = trimmed.indexOfFirst { it.isWhitespace() }
            if (spaceIdx <= 0) {
                throw LinkaverseException("expected BOOK chapter:verse")
            }
            val book = trimmed.substring(0, spaceIdx)
            if (book.length != 3 || !book.all { it in 'A'..'Z' || it in '0'..'9' }) {
                throw LinkaverseException("invalid book ID: $book")
            }
            val coords = trimmed.substring(spaceIdx).trimStart()
            if (coords.isEmpty()) throw LinkaverseException("missing verse coordinates")

            fun parseEndpoint(s: String, defaultChapter: Int?): VersePoint {
                val colon = s.indexOf(':')
                val chapter: Int
                val vs: String
                if (colon >= 0) {
                    chapter = parseNumber(s.substring(0, colon))
                    vs = s.substring(colon + 1)
                } else {
                    chapter = defaultChapter ?: throw LinkaverseException("missing chapter in $s")
                    vs = s
                }
                if (chapter <= 0) throw LinkaverseException("chapter must be positive")
                var digitEnd = 0
                while (digitEnd < vs.length && vs[digitEnd] in '0'..'9') digitEnd++
                val verse = parseNumber(vs.substring(0, digitEnd))
                val part = vs.substring(digitEnd)
                if (!part.all { it in 'a'..'z' }) {
                    throw LinkaverseException("invalid verse part: $part")
                }
                return VersePoint(book, chapter, verse, part)
            }

            val dash = coords.indexOf('-')
            val start: VersePoint
            val end: VersePoint
            if (dash >= 0) {
                start = parseEndpoint(coords.substring(0, dash), null)
                end = parseEndpoint(coords.substring(dash + 1), start.chapter)
            } else {
                start = parseEndpoint(coords, null)
                end = start
            }

            if (end.chapter < start.chapter ||
                (end.chapter == start.chapter && end.verse < start.verse) ||
                (end.chapter == start.chapter && end.verse == start.verse &&
                    start.part.isNotEmpty() && end.part.isNotEmpty() && end.part < start.part)
            ) {
                throw LinkaverseException("reversed range: $raw")
            }

            return VerseSpan(start, end)
        }
    }
}

internal fun coalesceSpans(points: List<VersePoint>): List<VerseSpan> {
    val seen = HashSet<VersePoint>(points.size)
    val spans = ArrayList<VerseSpan>()
    for (p in points) {
        if (!seen.add(p)) continue
        if (spans.isNotEmpty()) {
            val last = spans[spans.size - 1]
            if (last.end.book == p.book &&
                last.end.chapter == p.chapter &&
                last.end.verse + 1 == p.verse &&
                last.start.part.isEmpty() &&
                last.end.part.isEmpty() &&
                p.part.isEmpty()
            ) {
                spans[spans.size - 1] = VerseSpan(last.start, p)
                continue
            }
        }
        spans.add(VerseSpan(p, p))
    }
    return spans
}
