package org.linkaverse

private val OLD_TESTAMENT: Set<String> =
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL"
        .split(' ').toSet()
private val NEW_TESTAMENT: Set<String> =
    "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV"
        .split(' ').toSet()
private val PROTESTANT_66: Set<String> = OLD_TESTAMENT + NEW_TESTAMENT

internal data class OmissionEntry(
    val reason: String,
    val fallback: String?,
    val footnote: Boolean,
    val note: String?,
)

internal data class MappingEntry(
    val points: List<VersePoint>,
    val kind: String,
    val note: String?,
)

internal data class RuleEntry(
    val source: String,
    val target: String,
    val kind: String,
    val note: String?,
)

internal data class UnmappedEntry(
    val ref: String,
    val side: String,
    val note: String?,
)

internal data class ChapterKey(val book: String, val chapter: Int)

internal data class UnmappedMatch(val matched: Boolean, val note: String? = null)

internal class UnmappedSet {
    private val books: MutableMap<String, String?> = HashMap()
    private val chapters: MutableMap<ChapterKey, String?> = HashMap()
    private val points: MutableMap<VersePoint, String?> = HashMap()

    fun add(ref: String, note: String?, maxima: MaximaTable) {
        val raw = ref.trim()
        val sp = raw.indexOf(' ')
        if (sp < 0) {
            if (raw !in books) books[raw] = note
            return
        }
        val book = raw.substring(0, sp)
        val rest = raw.substring(sp + 1)
        if (':' !in rest) {
            val ch = rest.toIntOrNull() ?: return
            val key = ChapterKey(book, ch)
            if (key !in chapters) chapters[key] = note
            return
        }
        val pts = try {
            VerseSpan.parse(raw).expand(maxima)
        } catch (_: LinkaverseException) {
            return
        }
        for (pt in pts) {
            if (pt !in points) points[pt] = note
        }
    }

    fun match(p: VersePoint): UnmappedMatch {
        if (p in points) return UnmappedMatch(true, points[p])
        if (p.part.isNotEmpty() && p.whole in points) return UnmappedMatch(true, points[p.whole])
        val ck = ChapterKey(p.book, p.chapter)
        if (ck in chapters) return UnmappedMatch(true, chapters[ck])
        if (p.book in books) return UnmappedMatch(true, books[p.book])
        return UnmappedMatch(false)
    }
}

internal class DirectionTable {
    val direct: MutableMap<VersePoint, MappingEntry> = HashMap()
    val parts: MutableMap<VersePoint, MutableList<MappingEntry>> = HashMap()

    fun insertPair(src: VersePoint, dst: VersePoint, kind: String, note: String?) {
        val mapping = MappingEntry(listOf(dst), kind, note)
        if (src.part.isNotEmpty()) {
            parts.getOrPut(src.whole) { ArrayList() }
                .add(MappingEntry(listOf(dst), "partial", note))
        }
        direct.putIfAbsent(src, mapping)
    }

    fun divide(inverse: DirectionTable, one: VersePoint, many: List<VersePoint>, note: String?) {
        direct[one] = MappingEntry(many, "split", note)
        for (pt in many) {
            inverse.direct.putIfAbsent(pt, MappingEntry(listOf(one), "merged", note))
        }
    }
}

internal class CatalogNode(
    val parent: String?,
    val maxima: MutableMap<String, IntArray>,
) {
    val forward = DirectionTable()
    val inverse = DirectionTable()
    var excluded: Set<VersePoint> = emptySet()
    var absentInParent: Set<VersePoint> = emptySet()
    var omittedParent: Set<VersePoint> = emptySet()
    val unmappedSource = UnmappedSet()
    val unmappedParent = UnmappedSet()
    var canon: Set<String>? = null
    var bridges: List<VerseSpan> = emptyList()
    var omissions: Map<String, OmissionEntry> = emptyMap()
    var youversionId: Int? = null

    fun includes(book: String): Boolean = canon?.contains(book) ?: maxima.containsKey(book)

    fun inBounds(p: VersePoint): Boolean {
        val chapters = maxima[p.book] ?: return false
        if (p.chapter < 1 || p.chapter > chapters.size) return false
        val maxV = chapters[p.chapter - 1]
        return maxV > 0 && p.verse <= maxV
    }

    fun indexUnmapped(rows: List<UnmappedEntry>, parentMaxima: MaximaTable) {
        for (u in rows) {
            if (u.side == "both" || u.side == "source") {
                unmappedSource.add(u.ref, u.note, maxima)
            }
            if (u.side == "both" || u.side == "parent") {
                unmappedParent.add(u.ref, u.note, parentMaxima)
            }
        }
    }

    fun index(rows: List<RuleEntry>, parentMaxima: MaximaTable) {
        for (r in rows) {
            val src = VerseSpan.parse(r.source).expand(maxima)
            val dst = VerseSpan.parse(r.target).expand(parentMaxima)
            if (src.size == dst.size) {
                val kind = if (r.kind == "parallel_range" || r.kind == "cross_book") "renumbered" else r.kind
                for (i in src.indices) {
                    forward.insertPair(src[i], dst[i], kind, r.note)
                    inverse.insertPair(dst[i], src[i], kind, r.note)
                }
            } else if (src.size == 1 && dst.size > 1) {
                forward.divide(inverse, src[0], dst, r.note)
            } else if (dst.size == 1 && src.size > 1) {
                inverse.divide(forward, dst[0], src, r.note)
            }
        }
    }

    companion object {
        fun containsPoint(set: Set<VersePoint>, p: VersePoint): Boolean =
            set.isNotEmpty() && (p in set || (p.part.isNotEmpty() && p.whole in set))

        fun expandList(rows: List<JsonValue>, maxima: MaximaTable): Set<VersePoint> {
            if (rows.isEmpty()) return emptySet()
            val pts = HashSet<VersePoint>()
            for (v in rows) {
                pts.addAll(VerseSpan.parse(v.asText("excluded")).expand(maxima))
            }
            return pts
        }
    }
}

internal object CatalogLoader {
    private fun <T> lookup(pool: List<T>, index: Int): T {
        if (index < 0 || index >= pool.size) {
            throw LinkaverseException("invalid compact table index: $index")
        }
        return pool[index]
    }

    private fun formatRange(book: String, chapter: Int, first: Int, last: Int): String {
        if (chapter < 1 || first < 0 || last < first) {
            throw LinkaverseException("compact rule range out of bounds")
        }
        return if (first == last) "$book $chapter:$first" else "$book $chapter:$first-$last"
    }

    private fun decodeCompactRule(row: JsonValue): RuleEntry {
        val items = row.asArray("compact rule")
        return when (items.size) {
            3 -> RuleEntry(
                source = items[0].asText("rule.s"),
                target = items[1].asText("rule.t"),
                kind = items[2].asText("rule.k"),
                note = null,
            )
            7, 8 -> {
                val book = items[0].asText("rule.book")
                val chapter = items[1].asInt("rule.chapter")
                val vs = items[2].asInt("rule.vs")
                val ve = items[3].asInt("rule.ve")
                val co = items[4].asInt("rule.co")
                val vo = items[5].asInt("rule.vo")
                val kind = items[6].asText("rule.kind")
                val targetBook = if (items.size == 8) items[7].asText("rule.targetBook") else book
                RuleEntry(
                    source = formatRange(book, chapter, vs, ve),
                    target = formatRange(targetBook, chapter + co, vs + vo, ve + vo),
                    kind = kind,
                    note = null,
                )
            }
            else -> throw LinkaverseException("invalid compact rule tuple length: ${items.size}")
        }
    }

    private fun parseV1Rules(rows: List<JsonValue>): List<RuleEntry> =
        rows.map { r ->
            RuleEntry(
                source = r.get("s").asText("rule.s"),
                target = r.get("t").asText("rule.t"),
                kind = r.get("k").asText("rule.k"),
                note = r.optString("n"),
            )
        }

    private fun parseV1Unmapped(rows: List<JsonValue>): List<UnmappedEntry> =
        rows.map { u ->
            UnmappedEntry(
                ref = u.get("r").asText("um.r"),
                side = u.optString("s") ?: "both",
                note = u.optString("n"),
            )
        }

    private fun parseV2Unmapped(rows: List<JsonValue>): List<UnmappedEntry> =
        rows.map { u ->
            when (u) {
                is JsonValue.Str -> UnmappedEntry(ref = u.value, side = "both", note = null)
                is JsonValue.Arr -> {
                    if (u.items.size != 2) throw LinkaverseException("invalid compact unmapped entry")
                    UnmappedEntry(
                        ref = u.items[0].asText("um[0]"),
                        side = u.items[1].asText("um[1]"),
                        note = null,
                    )
                }
                else -> throw LinkaverseException("invalid compact unmapped entry")
            }
        }

    private fun parseCanon(canon: JsonValue): Set<String>? {
        val books = canon.opt("books")
        if (books != null) {
            return books.asArray("canon.books").map { it.asText("canon.books[]") }.toSet()
        }
        return when (canon.get("type").asText("canon.type")) {
            "nt_only" -> NEW_TESTAMENT
            "protestant_66" -> PROTESTANT_66
            else -> null
        }
    }

    private fun parseOmissions(rows: List<JsonValue>): Map<String, OmissionEntry> {
        if (rows.isEmpty()) return emptyMap()
        val out = HashMap<String, OmissionEntry>(rows.size)
        for (om in rows) {
            out[om.get("ref").asText("om.ref")] = OmissionEntry(
                reason = om.get("reason").asText("om.reason"),
                fallback = om.optString("fallbackAnchor"),
                footnote = om.opt("inFootnote")?.asBoolean("om.inFootnote") ?: false,
                note = om.optString("note"),
            )
        }
        return out
    }

    private fun applyChapterOverride(
        maxima: MutableMap<String, IntArray>,
        book: String,
        chapter: Int,
        count: Int,
    ) {
        if (chapter <= 0) throw LinkaverseException("zero or negative override chapter: $chapter")
        val existing = maxima[book]
        val updated = if (existing == null) {
            IntArray(chapter)
        } else if (existing.size < chapter) {
            existing.copyOf(chapter)
        } else {
            existing.copyOf()
        }
        updated[chapter - 1] = count
        maxima[book] = updated
    }

    private fun parseYouVersionFromExt(ext: JsonValue): Int? {
        val raw = ext.opt("youversion") as? JsonValue.Number ?: return null
        return raw.raw.toIntOrNull()?.takeIf { it > 0 }
    }

    private fun inferYouVersionFromProfileId(id: String): Int? {
        if (!id.startsWith("yvp-")) return null
        val dash = id.indexOf('-', startIndex = 4)
        if (dash <= 4) return null
        val digits = id.substring(4, dash)
        if (!digits.all { it in '0'..'9' }) return null
        return digits.toIntOrNull()?.takeIf { it > 0 }
    }

    fun load(input: String): Map<String, CatalogNode> {
        val bundle = JsonParser.parse(input)
        return when (val version = bundle.optString("bundleVersion") ?: "1.0.0") {
            "1.0.0" -> loadV1(bundle)
            "2.0.0" -> loadV2(bundle)
            else -> throw LinkaverseException("unsupported bundle version: $version")
        }
    }

    private fun loadV1(bundle: JsonValue): Map<String, CatalogNode> {
        val schemes = bundle.get("schemes").asObject("schemes")
        val nodes = HashMap<String, CatalogNode>()

        for ((id, raw) in schemes) {
            val maxima = HashMap<String, IntArray>()
            for ((book, arr) in raw.get("maxVerses").asObject("maxVerses")) {
                val list = arr.asArray("maxVerses[$book]")
                maxima[book] = IntArray(list.size) { i -> list[i].asNonNegativeInt("maxVerses[$book][$i]") }
            }
            nodes[id] = CatalogNode(raw.optString("basedOn"), maxima)
        }

        for ((id, raw) in schemes) {
            val node = nodes[id]!!
            val parentId = node.parent ?: id
            val parentMaxima = nodes[parentId]?.maxima
                ?: throw LinkaverseException("unknown parent scheme: $parentId")
            node.index(parseV1Rules(raw.list("mappings")), parentMaxima)
            node.excluded = CatalogNode.expandList(raw.list("ex"), node.maxima)
            node.absentInParent = CatalogNode.expandList(raw.list("ap"), node.maxima)
            node.omittedParent = CatalogNode.expandList(raw.list("op"), parentMaxima)
            node.indexUnmapped(parseV1Unmapped(raw.list("um")), parentMaxima)
        }

        for ((id, raw) in bundle.get("profiles").asObject("profiles")) {
            val base = raw.get("base").asText("base")
            if (base !in schemes) throw LinkaverseException("unknown base scheme: $base")
            val baseMaxima = nodes[base]!!.maxima
            val node = CatalogNode(base, HashMap(baseMaxima))
            raw.opt("mvo")?.asObject("mvo")?.forEach { (book, changes) ->
                changes.asObject("mvo[$book]").forEach { (chStr, cntVal) ->
                    val ch = chStr.toIntOrNull() ?: throw LinkaverseException("invalid override chapter: $chStr")
                    applyChapterOverride(node.maxima, book, ch, cntVal.asNonNegativeInt("mvo[$book][$chStr]"))
                }
            }
            node.canon = parseCanon(raw.get("canon"))
            node.omissions = parseOmissions(raw.list("om"))
            node.bridges = raw.list("br").map { VerseSpan.parse(it.asText("br[]")) }
            node.index(parseV1Rules(raw.list("mo")), baseMaxima)
            node.indexUnmapped(parseV1Unmapped(raw.list("um")), baseMaxima)
            raw.opt("ext")?.let { node.youversionId = parseYouVersionFromExt(it) }
            if (nodes.put(id, node) != null) {
                throw LinkaverseException("duplicate node: $id")
            }
        }
        return nodes
    }

    private fun loadV2(bundle: JsonValue): Map<String, CatalogNode> {
        val tables = bundle.get("tables")
        val chapters: List<IntArray> = tables.list("chapters").map { row ->
            val items = row.asArray("chapters[]")
            IntArray(items.size) { i -> items[i].asNonNegativeInt("chapters[][$i]") }
        }
        val rules: List<RuleEntry> = tables.list("rules").map { decodeCompactRule(it) }
        val canons: List<Set<String>?> = tables.list("canons").map { parseCanon(it) }
        val overrides: List<List<Pair<Int, Int>>> = tables.list("overrides").map { row ->
            val pairs = row.asArray("overrides[]")
            if (pairs.size % 2 != 0) throw LinkaverseException("odd-length compact override delta list")
            var ch = 0
            val decoded = ArrayList<Pair<Int, Int>>(pairs.size / 2)
            var i = 0
            while (i < pairs.size) {
                val delta = pairs[i].asNonNegativeInt("overrides.delta")
                if (delta <= 0) throw LinkaverseException("non-positive compact override chapter delta")
                ch += delta
                decoded.add(ch to pairs[i + 1].asNonNegativeInt("overrides.max"))
                i += 2
            }
            decoded
        }
        val mvoPool: List<List<Pair<String, Int>>> = tables.list("mvo").map { row ->
            row.asObject("mvo[]").entries.map { (book, idxVal) ->
                book to idxVal.asNonNegativeInt("mvo[$book]")
            }
        }
        val bridgeRefs: List<VerseSpan> = tables.list("bridgeRefs").map {
            VerseSpan.parse(it.asText("bridgeRefs[]"))
        }
        val brPool: List<List<VerseSpan>> = tables.list("br").map { row ->
            row.asArray("br[]").map { lookup(bridgeRefs, it.asNonNegativeInt("br[][]")) }
        }
        val omPool: List<Map<String, OmissionEntry>> = tables.list("om").map {
            parseOmissions(it.asArray("om[]"))
        }
        val moPool: List<List<RuleEntry>> = tables.list("mo").map { row ->
            row.asArray("mo[]").map { lookup(rules, it.asNonNegativeInt("mo[][]")) }
        }
        val umPool: List<List<UnmappedEntry>> = tables.list("um").map { row ->
            parseV2Unmapped(row.asArray("um[]"))
        }

        val schemes = bundle.get("schemes").asObject("schemes")
        val nodes = HashMap<String, CatalogNode>()

        for ((id, raw) in schemes) {
            val maxima = HashMap<String, IntArray>()
            for ((book, idxVal) in raw.get("maxVerses").asObject("maxVerses")) {
                maxima[book] = lookup(chapters, idxVal.asNonNegativeInt("maxVerses[$book]"))
            }
            nodes[id] = CatalogNode(raw.optString("basedOn"), maxima)
        }

        for ((id, raw) in schemes) {
            val node = nodes[id]!!
            val parentId = node.parent ?: id
            val parentMaxima = nodes[parentId]?.maxima
                ?: throw LinkaverseException("unknown parent scheme: $parentId")
            val schemeRules = raw.list("mappings").map { lookup(rules, it.asNonNegativeInt("mappings[]")) }
            node.index(schemeRules, parentMaxima)
            node.excluded = CatalogNode.expandList(raw.list("ex"), node.maxima)
            node.absentInParent = CatalogNode.expandList(raw.list("ap"), node.maxima)
            node.omittedParent = CatalogNode.expandList(raw.list("op"), parentMaxima)
            node.indexUnmapped(parseV2Unmapped(raw.list("um")), parentMaxima)
        }

        for ((id, raw) in bundle.get("profiles").asObject("profiles")) {
            val base = raw.get("base").asText("base")
            if (base !in schemes) throw LinkaverseException("unknown base scheme: $base")
            val baseMaxima = nodes[base]!!.maxima
            val node = CatalogNode(base, HashMap(baseMaxima))
            node.canon = lookup(canons, raw.get("canon").asNonNegativeInt("canon"))
            raw.opt("mvo")?.let { mvoIdx ->
                for ((book, ovIdx) in lookup(mvoPool, mvoIdx.asNonNegativeInt("mvo"))) {
                    for ((ch, cnt) in lookup(overrides, ovIdx)) {
                        applyChapterOverride(node.maxima, book, ch, cnt)
                    }
                }
            }
            raw.opt("om")?.let { node.omissions = lookup(omPool, it.asNonNegativeInt("om")) }
            raw.opt("br")?.let { node.bridges = lookup(brPool, it.asNonNegativeInt("br")) }
            raw.opt("mo")?.let { node.index(lookup(moPool, it.asNonNegativeInt("mo")), baseMaxima) }
            raw.opt("um")?.let { node.indexUnmapped(lookup(umPool, it.asNonNegativeInt("um")), baseMaxima) }
            val rawObj = raw.asObject("profile")
            node.youversionId = when (val ext = rawObj["ext"]) {
                null -> inferYouVersionFromProfileId(id)
                is JsonValue.Null -> null
                else -> parseYouVersionFromExt(ext)
            }
            if (nodes.put(id, node) != null) {
                throw LinkaverseException("duplicate node: $id")
            }
        }
        return nodes
    }
}
