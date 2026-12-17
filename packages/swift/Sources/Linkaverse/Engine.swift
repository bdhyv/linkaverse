import Foundation

private struct ResolutionEffects {
    var partial = false
    var split = false
    var merged = false
    var droppedAbsent = false
    var unmappedBooks: [String] = []
    var note: String?

    mutating func observe(_ mapping: MappingEntry) {
        switch mapping.kind {
        case "partial": partial = true
        case "split": split = true
        case "merged": merged = true
        default: break
        }
        if note == nil {
            note = mapping.note
        }
    }
}

private struct PathStep {
    let from: String
    let to: String
    let nodeId: String
    let upward: Bool
}

private func preferYouVersionCandidate(existing: String?, candidate: String) -> Bool {
    guard let existing else { return true }
    let candYvp = candidate.hasPrefix("yvp-")
    let existYvp = existing.hasPrefix("yvp-")
    if candYvp != existYvp {
        return candYvp
    }
    return candidate < existing
}

/// Immutable, thread-safe (`Sendable`) offline Bible reference resolver.
/// Load a v1 full (`1.0.0`) or v2 delta-encoded compact (`2.0.0`) bundle once and reuse across lookups.
public final class LinkaverseEngine: Sendable {
    private let nodes: [String: CatalogNode]
    private let youversionIndex: [Int: String]

    /// Load a Linkaverse v1 (`1.0.0`) or compact v2 (`2.0.0`) JSON bundle from raw `Data`.
    public init(bundleData: Data) throws {
        let loaded = try Self.loadNodes(from: bundleData)
        var yvpIdx: [Int: String] = [:]
        for (id, node) in loaded {
            if let bid = node.youversionId, bid > 0,
               preferYouVersionCandidate(existing: yvpIdx[bid], candidate: id) {
                yvpIdx[bid] = id
            }
        }
        self.nodes = loaded
        self.youversionIndex = yvpIdx
        for id in loaded.keys where loaded[id]?.parent == nil || loaded[id] != nil {
            _ = try self.ancestors(of: id)
        }
    }

    /// Load a Linkaverse v1 (`1.0.0`) or compact v2 (`2.0.0`) JSON bundle from a UTF-8 `String`.
    public convenience init(bundleString: String) throws {
        guard let data = bundleString.data(using: .utf8) else {
            throw LinkaverseError("bundle string is not valid UTF-8")
        }
        try self.init(bundleData: data)
    }

    /// Sorted list of all loaded scheme and translation profile IDs.
    public func availableIds() -> [String] {
        nodes.keys.sorted()
    }

    /// Look up the canonical Linkaverse profile ID for a numeric YouVersion Bible ID
    /// (for example, `59` -> `"yvp-59-esv"`).
    public func profileId(forYouVersionId bibleId: Int) -> String? {
        guard bibleId > 0 else { return nil }
        return youversionIndex[bibleId]
    }

    /// Resolve a verse or range using numeric YouVersion Bible IDs (for example, `59` -> `116`).
    public func resolve(
        _ reference: String,
        fromYouVersion sourceBibleId: Int,
        toYouVersion targetBibleId: Int
    ) throws -> Resolution {
        guard let source = profileId(forYouVersionId: sourceBibleId) else {
            throw LinkaverseError("unknown YouVersion Bible ID: \(sourceBibleId)")
        }
        guard let target = profileId(forYouVersionId: targetBibleId) else {
            throw LinkaverseError("unknown YouVersion Bible ID: \(targetBibleId)")
        }
        return try resolve(reference, from: source, to: target)
    }

    private func ancestors(of id: String) throws -> [String] {
        var chain: [String] = []
        var visited = Set<String>()
        var current: String? = id
        while let cur = current {
            guard visited.insert(cur).inserted else {
                throw LinkaverseError("cycle at \(cur)")
            }
            guard let node = nodes[cur] else {
                throw LinkaverseError("unknown scheme or profile: \(cur)")
            }
            chain.append(cur)
            current = node.parent
        }
        return chain
    }

    private func path(from source: String, to target: String) throws -> [PathStep] {
        let up = try ancestors(of: source)
        let down = try ancestors(of: target)
        let downSet = Set(down)
        guard let common = up.first(where: { downSet.contains($0) }) else {
            throw LinkaverseError("no common ancestor between \(source) and \(target)")
        }
        var steps: [PathStep] = []
        for i in 0..<(up.count - 1) {
            if up[i] == common { break }
            steps.append(PathStep(from: up[i], to: up[i + 1], nodeId: up[i], upward: true))
        }
        if let below = down.firstIndex(of: common), below > 0 {
            for i in stride(from: below - 1, through: 0, by: -1) {
                steps.append(PathStep(from: down[i + 1], to: down[i], nodeId: down[i], upward: false))
            }
        }
        return steps
    }

    private func wholeRenumber(
        index: DirectionTable,
        reverse: DirectionTable,
        point: VersePoint
    ) -> MappingEntry? {
        guard let entry = index.direct[point],
              entry.points.count == 1,
              (entry.kind == "renumber" || entry.kind == "renumbered"),
              entry.points[0].part.isEmpty else {
            return nil
        }
        let dst = entry.points[0]
        guard let back = reverse.direct[dst],
              (back.kind == "renumber" || back.kind == "renumbered"),
              back.points == [point] else {
            return nil
        }
        return entry
    }

    private func translate(
        index: DirectionTable,
        reverse: DirectionTable,
        node: CatalogNode,
        upward: Bool,
        points: [VersePoint],
        effects: inout ResolutionEffects
    ) -> [VersePoint] {
        var next: [VersePoint] = []
        next.reserveCapacity(points.count)
        for p in points {
            if let m = index.direct[p] {
                effects.observe(m)
                next.append(contentsOf: m.points)
                continue
            }
            if let parts = index.parts[p] {
                for m in parts {
                    effects.observe(m)
                    next.append(contentsOf: m.points)
                }
                continue
            }
            if !p.part.isEmpty, let m = wholeRenumber(index: index, reverse: reverse, point: p.whole) {
                effects.observe(m)
                effects.partial = true
                let t = m.points[0]
                next.append(VersePoint(book: t.book, chapter: t.chapter, verse: t.verse, part: p.part))
                continue
            }
            if upward && CatalogNode.containsPoint(node.excluded, p) {
                effects.partial = true
            } else if upward && CatalogNode.containsPoint(node.absentInParent, p) {
                effects.partial = true
                effects.droppedAbsent = true
            } else if upward {
                let um = node.unmappedSource.match(p)
                if um.matched {
                    effects.partial = true
                    effects.unmappedBooks.append(p.book)
                    if effects.note == nil { effects.note = um.note }
                } else {
                    next.append(p)
                }
            } else if CatalogNode.containsPoint(node.omittedParent, p) || CatalogNode.containsPoint(node.excluded, p) {
                effects.partial = true
                effects.droppedAbsent = true
            } else {
                let um = node.unmappedParent.match(p)
                if um.matched {
                    effects.partial = true
                    effects.unmappedBooks.append(p.book)
                    if effects.note == nil { effects.note = um.note }
                } else {
                    next.append(p)
                }
            }
        }
        return next
    }

    /// Resolve a USFM verse or same-book range from `source` to `target`.
    public func resolve(_ reference: String, from source: String, to target: String) throws -> Resolution {
        let steps = try path(from: source, to: target)
        let span = try VerseSpan.parse(reference)
        guard let srcNode = nodes[source], let dstNode = nodes[target] else {
            throw LinkaverseError("unknown scheme or profile")
        }
        let normSrc = span.description
        // Validate before expansion can skip an empty chapter or an invalid start.
        guard srcNode.includes(book: span.start.book),
              srcNode.inBounds(span.start), srcNode.inBounds(span.end),
              let chapters = srcNode.maxima[span.start.book],
              chapters[(span.start.chapter - 1)..<span.end.chapter].allSatisfy({ $0 > 0 }) else {
            return Resolution(source: source, sourceRef: normSrc, target: target, status: .unmapped, targets: [])
        }

        if source == target {
            return Resolution(
                source: source,
                sourceRef: normSrc,
                target: target,
                status: .exact,
                targets: [normSrc]
            )
        }

        var points = try span.expand(maxima: srcNode.maxima)
        // Labeled subverse ranges (e.g. EST 1:1a-1c) select actual defined labels on the first matching edge.
        if span.start.whole == span.end.whole
            && !span.start.part.isEmpty
            && !span.end.part.isEmpty
            && span.start != span.end {
            points.removeAll()
            var whole = span.start.whole
            for step in steps {
                guard let node = nodes[step.nodeId] else { continue }
                let index = step.upward ? node.forward : node.inverse
                let reverse = step.upward ? node.inverse : node.forward
                let labels = index.direct.keys.filter {
                    $0.book == whole.book && $0.chapter == whole.chapter && $0.verse == whole.verse && !$0.part.isEmpty
                }
                if !labels.isEmpty {
                    points = labels
                        .filter { span.start.part <= $0.part && $0.part <= span.end.part }
                        .map { VersePoint(book: span.start.book, chapter: span.start.chapter, verse: span.start.verse, part: $0.part) }
                        .sorted()
                    break
                }
                if index.direct[whole] != nil {
                    guard let m = wholeRenumber(index: index, reverse: reverse, point: whole) else {
                        break
                    }
                    whole = m.points[0]
                }
            }
            if points.first != span.start || points.last != span.end {
                return Resolution(
                    source: source,
                    sourceRef: normSrc,
                    target: target,
                    status: .unmapped,
                    targets: []
                )
            }
        }

        let sourceCount = points.count
        var effects = ResolutionEffects()
        var hops: [Hop] = []

        if !srcNode.excluded.isEmpty {
            let filtered = points.filter { !CatalogNode.containsPoint(srcNode.excluded, $0) }
            if filtered.count != points.count {
                effects.partial = true
            }
            points = filtered
        }

        for step in steps {
            guard let node = nodes[step.nodeId] else { continue }
            let index = step.upward ? node.forward : node.inverse
            let reverse = step.upward ? node.inverse : node.forward
            points = translate(index: index, reverse: reverse, node: node, upward: step.upward, points: points, effects: &effects)
            hops.append(Hop(
                from: step.from,
                to: step.to,
                ref: coalesceSpans(points).map(\.description).joined(separator: ", ")
            ))
        }

        if !dstNode.excluded.isEmpty {
            let filtered = points.filter { !CatalogNode.containsPoint(dstNode.excluded, $0) }
            if filtered.count != points.count {
                effects.partial = true
                effects.droppedAbsent = true
            }
            points = filtered
        }

        if points.isEmpty {
            if !effects.droppedAbsent
                && !effects.unmappedBooks.isEmpty
                && effects.unmappedBooks.allSatisfy({ !dstNode.includes(book: $0) }) {
                return Resolution(
                    source: source,
                    sourceRef: normSrc,
                    target: target,
                    status: .absentCanon,
                    targets: [],
                    hops: hops,
                    note: "Book \(effects.unmappedBooks[0]) is not present in \(target)."
                )
            }
            return Resolution(
                source: source,
                sourceRef: normSrc,
                target: target,
                status: (effects.droppedAbsent && effects.unmappedBooks.isEmpty) ? .absentTextualVariant : .unmapped,
                targets: [],
                hops: hops,
                note: effects.note
            )
        }

        if !points.contains(where: { dstNode.includes(book: $0.book) }) {
            return Resolution(
                source: source,
                sourceRef: normSrc,
                target: target,
                status: .absentCanon,
                targets: [],
                hops: hops,
                note: "Book \(points[0].book) is not present in \(target)."
            )
        }

        let presentPoints = points.filter { dstNode.includes(book: $0.book) }
        if presentPoints.count != points.count {
            points = presentPoints
            effects.partial = true
        }

        if !dstNode.omissions.isEmpty {
            var firstOmission: OmissionEntry? = nil
            var kept: [VersePoint] = []
            for p in points {
                if let om = dstNode.omissions[p.description] {
                    if firstOmission == nil { firstOmission = om }
                } else {
                    kept.append(p)
                }
            }
            points = kept
            if let om = firstOmission {
                if points.isEmpty {
                    let status: ResolutionStatus
                    switch om.reason {
                    case "editorial": status = .unmapped
                    case "textual_variant": status = .absentTextualVariant
                    default: status = .absentCanon
                    }
                    let fb = om.fallback.map { Fallback(ref: $0, kind: "surrounding_context", inFootnote: om.footnote) }
                    return Resolution(
                        source: source,
                        sourceRef: normSrc,
                        target: target,
                        status: status,
                        targets: [],
                        hops: hops,
                        fallback: fb,
                        note: om.note
                    )
                }
                effects.partial = true
                if effects.note == nil {
                    effects.note = om.note
                }
            }
        }

        if !dstNode.bridges.isEmpty {
            var seen = Set<VerseSpan>()
            var plain: [VersePoint] = []
            var output: [VerseSpan] = []
            for p in points {
                if let bridge = dstNode.bridges.first(where: { $0.containsMarker(p) }) {
                    if seen.insert(bridge).inserted {
                        output.append(contentsOf: coalesceSpans(plain))
                        plain.removeAll()
                        output.append(bridge)
                    }
                } else if dstNode.inBounds(p) {
                    plain.append(p)
                } else {
                    effects.partial = true
                }
            }
            if !seen.isEmpty {
                output.append(contentsOf: coalesceSpans(plain))
                return Resolution(
                    source: source,
                    sourceRef: normSrc,
                    target: target,
                    status: effects.partial ? .partial : .merged,
                    targets: output.map(\.description),
                    hops: hops,
                    note: effects.note
                )
            }
            points = plain
        } else {
            let filtered = points.filter { dstNode.inBounds($0) }
            if filtered.count != points.count {
                effects.partial = true
            }
            points = filtered
        }

        if points.isEmpty {
            return Resolution(
                source: source,
                sourceRef: normSrc,
                target: target,
                status: .unmapped,
                targets: [],
                hops: hops,
                note: effects.note
            )
        }

        let spans = coalesceSpans(points)
        let uniqueCount = Set(points).count
        let status: ResolutionStatus
        if effects.partial || spans.contains(where: { !$0.start.part.isEmpty || !$0.end.part.isEmpty }) {
            status = .partial
        } else if sourceCount == 1 && uniqueCount > 1 {
            status = .split
        } else if sourceCount > 1 && uniqueCount < sourceCount {
            status = .merged
        } else if effects.split {
            status = .split
        } else if effects.merged {
            status = .merged
        } else if spans.count == 1 && spans[0] == span {
            status = .exact
        } else {
            status = .renumbered
        }

        return Resolution(
            source: source,
            sourceRef: normSrc,
            target: target,
            status: status,
            targets: spans.map(\.description),
            hops: hops,
            note: effects.note
        )
    }
}
