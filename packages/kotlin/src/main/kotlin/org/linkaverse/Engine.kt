package org.linkaverse

private class ResolutionEffects {
    var partial = false
    var split = false
    var merged = false
    var droppedAbsent = false
    val unmappedBooks = ArrayList<String>()
    var note: String? = null

    fun observe(mapping: MappingEntry) {
        when (mapping.kind) {
            "partial" -> partial = true
            "split" -> split = true
            "merged" -> merged = true
        }
        if (note == null) note = mapping.note
    }
}

private data class PathStep(
    val from: String,
    val to: String,
    val node: CatalogNode,
    val upward: Boolean,
)

private fun preferYouVersionCandidate(existing: String?, candidate: String): Boolean {
    if (existing == null) return true
    val candYvp = candidate.startsWith("yvp-")
    val existYvp = existing.startsWith("yvp-")
    if (candYvp != existYvp) return candYvp
    return candidate < existing
}

/**
 * Immutable, thread-safe offline Bible reference resolver.
 * Load a v1 full (`1.0.0`) or v2 delta-encoded compact (`2.0.0`) bundle once via [fromBundle]
 * and reuse across lookups.
 */
class LinkaverseEngine private constructor(
    private val nodes: Map<String, CatalogNode>,
) {
    private val youversionIndex: Map<Int, String>

    init {
        val yvpIdx = HashMap<Int, String>()
        for ((id, node) in nodes) {
            val bid = node.youversionId
            if (bid != null && bid > 0 && preferYouVersionCandidate(yvpIdx[bid], id)) {
                yvpIdx[bid] = id
            }
        }
        youversionIndex = yvpIdx
        for (id in nodes.keys) {
            ancestors(id)
        }
    }

    /** Sorted list of all loaded scheme and translation profile IDs. */
    fun availableIds(): List<String> = nodes.keys.sorted()

    /**
     * Look up the canonical Linkaverse profile ID for a numeric YouVersion Bible ID
     * (for example, `59` -> `"yvp-59-esv"`).
     */
    fun profileIdForYouVersion(bibleId: Int): String? =
        if (bibleId > 0) youversionIndex[bibleId] else null

    /** Resolve a verse or range using numeric YouVersion Bible IDs (for example, `59` -> `116`). */
    fun resolveYouVersion(reference: String, sourceBibleId: Int, targetBibleId: Int): Resolution {
        val source = profileIdForYouVersion(sourceBibleId)
            ?: throw LinkaverseException("unknown YouVersion Bible ID: $sourceBibleId")
        val target = profileIdForYouVersion(targetBibleId)
            ?: throw LinkaverseException("unknown YouVersion Bible ID: $targetBibleId")
        return resolve(reference, source, target)
    }

    private fun ancestors(id: String): List<String> {
        val chain = ArrayList<String>()
        val visited = HashSet<String>()
        var current: String? = id
        while (current != null) {
            if (!visited.add(current)) {
                throw LinkaverseException("cycle at $current")
            }
            val node = nodes[current]
                ?: throw LinkaverseException("unknown scheme or profile: $current")
            chain.add(current)
            current = node.parent
        }
        return chain
    }

    private fun path(source: String, target: String): List<PathStep> {
        val up = ancestors(source)
        val down = ancestors(target)
        val downSet = down.toHashSet()
        val common = up.firstOrNull { it in downSet }
            ?: throw LinkaverseException("no common ancestor between $source and $target")
        val steps = ArrayList<PathStep>()
        for (i in 0 until up.size - 1) {
            if (up[i] == common) break
            steps.add(PathStep(up[i], up[i + 1], nodes[up[i]]!!, upward = true))
        }
        val below = down.indexOf(common)
        for (i in below - 1 downTo 0) {
            steps.add(PathStep(down[i + 1], down[i], nodes[down[i]]!!, upward = false))
        }
        return steps
    }

    private fun wholeRenumber(
        index: DirectionTable,
        reverse: DirectionTable,
        point: VersePoint,
    ): MappingEntry? {
        val entry = index.direct[point] ?: return null
        if (entry.points.size != 1) return null
        if (entry.kind != "renumber" && entry.kind != "renumbered") return null
        val dst = entry.points[0]
        if (dst.part.isNotEmpty()) return null
        val back = reverse.direct[dst] ?: return null
        if ((back.kind == "renumber" || back.kind == "renumbered") && back.points == listOf(point)) {
            return entry
        }
        return null
    }

    private fun translate(
        index: DirectionTable,
        reverse: DirectionTable,
        node: CatalogNode,
        upward: Boolean,
        points: List<VersePoint>,
        effects: ResolutionEffects,
    ): MutableList<VersePoint> {
        val next = ArrayList<VersePoint>(points.size)
        for (p in points) {
            val direct = index.direct[p]
            if (direct != null) {
                effects.observe(direct)
                next.addAll(direct.points)
                continue
            }
            val parts = index.parts[p]
            if (parts != null) {
                for (m in parts) {
                    effects.observe(m)
                    next.addAll(m.points)
                }
                continue
            }
            if (p.part.isNotEmpty()) {
                val m = wholeRenumber(index, reverse, p.whole)
                if (m != null) {
                    effects.observe(m)
                    effects.partial = true
                    next.add(m.points[0].copy(part = p.part))
                    continue
                }
            }
            when {
                upward && CatalogNode.containsPoint(node.excluded, p) -> {
                    effects.partial = true
                }
                upward && CatalogNode.containsPoint(node.absentInParent, p) -> {
                    effects.partial = true
                    effects.droppedAbsent = true
                }
                upward -> {
                    val um = node.unmappedSource.match(p)
                    if (um.matched) {
                        effects.partial = true
                        effects.unmappedBooks.add(p.book)
                        if (effects.note == null) effects.note = um.note
                    } else {
                        next.add(p)
                    }
                }
                CatalogNode.containsPoint(node.omittedParent, p) ||
                    CatalogNode.containsPoint(node.excluded, p) -> {
                    effects.partial = true
                    effects.droppedAbsent = true
                }
                else -> {
                    val um = node.unmappedParent.match(p)
                    if (um.matched) {
                        effects.partial = true
                        effects.unmappedBooks.add(p.book)
                        if (effects.note == null) effects.note = um.note
                    } else {
                        next.add(p)
                    }
                }
            }
        }
        return next
    }

    /** Resolve a USFM verse or same-book range from [source] to [target]. */
    fun resolve(reference: String, source: String, target: String): Resolution {
        val steps = path(source, target)
        val span = VerseSpan.parse(reference)
        val srcNode = nodes[source]!!
        val dstNode = nodes[target]!!
        val normSrc = span.toString()
        // Validate before expansion can skip an empty chapter or an invalid start.
        val chapters = srcNode.maxima[span.start.book]
        if (chapters == null || !srcNode.includes(span.start.book) ||
            !srcNode.inBounds(span.start) || !srcNode.inBounds(span.end) ||
            (span.start.chapter until span.end.chapter - 1).any { chapters[it] <= 0 }
        ) {
            return Resolution(source = source, sourceRef = normSrc, target = target,
                status = ResolutionStatus.UNMAPPED, targets = emptyList())
        }

        if (source == target) {
            return Resolution(
                source = source,
                sourceRef = normSrc,
                target = target,
                status = ResolutionStatus.EXACT,
                targets = listOf(normSrc),
            )
        }

        var points = span.expand(srcNode.maxima).toMutableList()
        if (span.start.whole == span.end.whole &&
            span.start.part.isNotEmpty() &&
            span.end.part.isNotEmpty() &&
            span.start != span.end
        ) {
            points.clear()
            var whole = span.start.whole
            for (step in steps) {
                val index = if (step.upward) step.node.forward else step.node.inverse
                val reverse = if (step.upward) step.node.inverse else step.node.forward
                val labels = index.direct.keys.filter {
                    it.book == whole.book && it.chapter == whole.chapter && it.verse == whole.verse && it.part.isNotEmpty()
                }
                if (labels.isNotEmpty()) {
                    points = labels
                        .filter { span.start.part <= it.part && it.part <= span.end.part }
                        .map { span.start.copy(part = it.part) }
                        .sorted()
                        .toMutableList()
                    break
                }
                if (whole in index.direct) {
                    val m = wholeRenumber(index, reverse, whole) ?: break
                    whole = m.points[0]
                }
            }
            if (points.firstOrNull() != span.start || points.lastOrNull() != span.end) {
                return Resolution(
                    source = source,
                    sourceRef = normSrc,
                    target = target,
                    status = ResolutionStatus.UNMAPPED,
                    targets = emptyList(),
                )
            }
        }

        val sourceCount = points.size
        val effects = ResolutionEffects()
        val hops = ArrayList<Hop>(steps.size)

        if (srcNode.excluded.isNotEmpty()) {
            val before = points.size
            points.removeAll { CatalogNode.containsPoint(srcNode.excluded, it) }
            if (points.size != before) effects.partial = true
        }

        for (step in steps) {
            val index = if (step.upward) step.node.forward else step.node.inverse
            val reverse = if (step.upward) step.node.inverse else step.node.forward
            points = translate(index, reverse, step.node, step.upward, points, effects)
            hops.add(
                Hop(
                    from = step.from,
                    to = step.to,
                    ref = coalesceSpans(points).joinToString(", ") { it.toString() },
                ),
            )
        }

        if (dstNode.excluded.isNotEmpty()) {
            val before = points.size
            points.removeAll { CatalogNode.containsPoint(dstNode.excluded, it) }
            if (points.size != before) {
                effects.partial = true
                effects.droppedAbsent = true
            }
        }

        if (points.isEmpty()) {
            if (!effects.droppedAbsent &&
                effects.unmappedBooks.isNotEmpty() &&
                effects.unmappedBooks.all { !dstNode.includes(it) }
            ) {
                return Resolution(
                    source = source,
                    sourceRef = normSrc,
                    target = target,
                    status = ResolutionStatus.ABSENT_CANON,
                    targets = emptyList(),
                    hops = hops,
                    note = "Book ${effects.unmappedBooks[0]} is not present in $target.",
                )
            }
            return Resolution(
                source = source,
                sourceRef = normSrc,
                target = target,
                status = if (effects.droppedAbsent && effects.unmappedBooks.isEmpty()) {
                    ResolutionStatus.ABSENT_TEXTUAL_VARIANT
                } else {
                    ResolutionStatus.UNMAPPED
                },
                targets = emptyList(),
                hops = hops,
                note = effects.note,
            )
        }

        if (points.none { dstNode.includes(it.book) }) {
            return Resolution(
                source = source,
                sourceRef = normSrc,
                target = target,
                status = ResolutionStatus.ABSENT_CANON,
                targets = emptyList(),
                hops = hops,
                note = "Book ${points[0].book} is not present in $target.",
            )
        }

        val beforeCanon = points.size
        points.retainAll { dstNode.includes(it.book) }
        if (points.size != beforeCanon) effects.partial = true

        if (dstNode.omissions.isNotEmpty()) {
            var firstOmission: OmissionEntry? = null
            val kept = ArrayList<VersePoint>(points.size)
            for (p in points) {
                val om = dstNode.omissions[p.toString()]
                if (om != null) {
                    if (firstOmission == null) firstOmission = om
                } else {
                    kept.add(p)
                }
            }
            points = kept
            if (firstOmission != null) {
                if (points.isEmpty()) {
                    val status = when (firstOmission.reason) {
                        "editorial" -> ResolutionStatus.UNMAPPED
                        "textual_variant" -> ResolutionStatus.ABSENT_TEXTUAL_VARIANT
                        else -> ResolutionStatus.ABSENT_CANON
                    }
                    val fb = firstOmission.fallback?.let {
                        Fallback(ref = it, kind = "surrounding_context", inFootnote = firstOmission.footnote)
                    }
                    return Resolution(
                        source = source,
                        sourceRef = normSrc,
                        target = target,
                        status = status,
                        targets = emptyList(),
                        hops = hops,
                        fallback = fb,
                        note = firstOmission.note,
                    )
                }
                effects.partial = true
                if (effects.note == null) effects.note = firstOmission.note
            }
        }

        if (dstNode.bridges.isNotEmpty()) {
            val seen = HashSet<VerseSpan>()
            val plain = ArrayList<VersePoint>()
            val output = ArrayList<VerseSpan>()
            for (p in points) {
                val bridge = dstNode.bridges.firstOrNull { it.containsMarker(p) }
                if (bridge != null) {
                    if (seen.add(bridge)) {
                        output.addAll(coalesceSpans(plain))
                        plain.clear()
                        output.add(bridge)
                    }
                } else if (dstNode.inBounds(p)) {
                    plain.add(p)
                } else {
                    effects.partial = true
                }
            }
            if (seen.isNotEmpty()) {
                output.addAll(coalesceSpans(plain))
                return Resolution(
                    source = source,
                    sourceRef = normSrc,
                    target = target,
                    status = if (effects.partial) ResolutionStatus.PARTIAL else ResolutionStatus.MERGED,
                    targets = output.map { it.toString() },
                    hops = hops,
                    note = effects.note,
                )
            }
            points = plain
        } else {
            val beforeBounds = points.size
            points.retainAll { dstNode.inBounds(it) }
            if (points.size != beforeBounds) effects.partial = true
        }

        if (points.isEmpty()) {
            return Resolution(
                source = source,
                sourceRef = normSrc,
                target = target,
                status = ResolutionStatus.UNMAPPED,
                targets = emptyList(),
                hops = hops,
                note = effects.note,
            )
        }

        val spans = coalesceSpans(points)
        val uniqueCount = points.toHashSet().size
        val status = when {
            effects.partial || spans.any { it.start.part.isNotEmpty() || it.end.part.isNotEmpty() } ->
                ResolutionStatus.PARTIAL
            sourceCount == 1 && uniqueCount > 1 -> ResolutionStatus.SPLIT
            sourceCount > 1 && uniqueCount < sourceCount -> ResolutionStatus.MERGED
            effects.split -> ResolutionStatus.SPLIT
            effects.merged -> ResolutionStatus.MERGED
            spans.size == 1 && spans[0] == span -> ResolutionStatus.EXACT
            else -> ResolutionStatus.RENUMBERED
        }

        return Resolution(
            source = source,
            sourceRef = normSrc,
            target = target,
            status = status,
            targets = spans.map { it.toString() },
            hops = hops,
            note = effects.note,
        )
    }

    companion object {
        /** Load either a v1 full (`1.0.0`) or compact v2 (`2.0.0`) JSON bundle string. */
        @JvmStatic
        fun fromBundle(json: String): LinkaverseEngine =
            LinkaverseEngine(CatalogLoader.load(json))
    }
}
