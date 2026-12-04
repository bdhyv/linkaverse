import Foundation

private let oldTestamentBooks: Set<String> = Set(
    "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL"
        .split(separator: " ").map(String.init)
)
private let newTestamentBooks: Set<String> = Set(
    "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV"
        .split(separator: " ").map(String.init)
)
private let protestant66Books: Set<String> = oldTestamentBooks.union(newTestamentBooks)

struct OmissionEntry: Sendable {
    let reason: String
    let fallback: String?
    let footnote: Bool
    let note: String?
}

struct MappingEntry: Sendable {
    let points: [VersePoint]
    let kind: String
    let note: String?
}

struct RuleEntry: Sendable {
    let source: String
    let target: String
    let kind: String
    let note: String?
}

struct DirectionTable: Sendable {
    var direct: [VersePoint: MappingEntry] = [:]
    var parts: [VersePoint: [MappingEntry]] = [:]

    mutating func insertPair(src: VersePoint, dst: VersePoint, kind: String, note: String?) {
        let mapping = MappingEntry(points: [dst], kind: kind, note: note)
        if !src.part.isEmpty {
            parts[src.whole, default: []].append(
                MappingEntry(points: [dst], kind: "partial", note: note)
            )
        }
        if direct[src] == nil {
            direct[src] = mapping
        }
    }

    mutating func divide(inverse: inout DirectionTable, one: VersePoint, many: [VersePoint], note: String?) {
        direct[one] = MappingEntry(points: many, kind: "split", note: note)
        for pt in many {
            if inverse.direct[pt] == nil {
                inverse.direct[pt] = MappingEntry(points: [one], kind: "merged", note: note)
            }
        }
    }
}

struct CatalogNode: Sendable {
    var parent: String?
    var maxima: MaximaTable
    var forward = DirectionTable()
    var inverse = DirectionTable()
    var excluded: Set<VersePoint> = []
    var absentInParent: Set<VersePoint> = []
    var omittedParent: Set<VersePoint> = []
    var canon: Set<String>?
    var bridges: [VerseSpan] = []
    var omissions: [String: OmissionEntry] = [:]

    func includes(book: String) -> Bool {
        if let canon {
            return canon.contains(book)
        }
        return maxima[book] != nil
    }

    static func containsPoint(_ set: Set<VersePoint>, _ p: VersePoint) -> Bool {
        guard !set.isEmpty else { return false }
        if set.contains(p) { return true }
        return !p.part.isEmpty && set.contains(p.whole)
    }

    static func expandList(_ rows: [JSONValue], maxima: MaximaTable) throws -> Set<VersePoint> {
        var pts = Set<VersePoint>()
        for v in rows {
            for pt in try VerseSpan.parse(try v.text("excluded")).expand(maxima: maxima) {
                pts.insert(pt)
            }
        }
        return pts
    }

    mutating func index(_ rows: [RuleEntry], parentMaxima: MaximaTable) throws {
        for r in rows {
            let src = try VerseSpan.parse(r.source).expand(maxima: maxima)
            let dst = try VerseSpan.parse(r.target).expand(maxima: parentMaxima)
            if src.count == dst.count {
                let kind = (r.kind == "parallel_range" || r.kind == "cross_book") ? "renumbered" : r.kind
                for (a, b) in zip(src, dst) {
                    forward.insertPair(src: a, dst: b, kind: kind, note: r.note)
                    inverse.insertPair(src: b, dst: a, kind: kind, note: r.note)
                }
            } else if src.count == 1 && dst.count > 1 {
                forward.divide(inverse: &inverse, one: src[0], many: dst, note: r.note)
            } else if dst.count == 1 && src.count > 1 {
                inverse.divide(inverse: &forward, one: dst[0], many: src, note: r.note)
            }
        }
    }
}

private func lookup<T>(_ pool: [T], index: Int) throws -> T {
    guard index >= 0 && index < pool.count else {
        throw LinkaverseError("invalid compact table index: \(index)")
    }
    return pool[index]
}

private func formatCompactRange(book: String, chapter: Int, first: Int, last: Int) throws -> String {
    guard chapter >= 1, first >= 0, last >= first else {
        throw LinkaverseError("compact rule range out of bounds")
    }
    return first == last ? "\(book) \(chapter):\(first)" : "\(book) \(chapter):\(first)-\(last)"
}

private func decodeCompactRule(_ row: JSONValue) throws -> RuleEntry {
    let items = try row.array("compact rule")
    if items.count == 3 {
        return RuleEntry(
            source: try items[0].text("rule.s"),
            target: try items[1].text("rule.t"),
            kind: try items[2].text("rule.k"),
            note: nil
        )
    }
    if items.count == 7 || items.count == 8 {
        let book = try items[0].text("rule.book")
        let chapter = try items[1].int("rule.chapter")
        let vs = try items[2].int("rule.vs")
        let ve = try items[3].int("rule.ve")
        let co = try items[4].int("rule.co")
        let vo = try items[5].int("rule.vo")
        let kind = try items[6].text("rule.kind")
        let targetBook = items.count == 8 ? try items[7].text("rule.targetBook") : book
        return RuleEntry(
            source: try formatCompactRange(book: book, chapter: chapter, first: vs, last: ve),
            target: try formatCompactRange(book: targetBook, chapter: chapter + co, first: vs + vo, last: ve + vo),
            kind: kind,
            note: nil
        )
    }
    throw LinkaverseError("invalid compact rule tuple length: \(items.count)")
}

private func parseV1Rules(_ rows: [JSONValue]) throws -> [RuleEntry] {
    try rows.map { r in
        RuleEntry(
            source: try r.get("s").text("rule.s"),
            target: try r.get("t").text("rule.t"),
            kind: try r.get("k").text("rule.k"),
            note: try r.optString("n")
        )
    }
}

private func parseCanon(_ canon: JSONValue) throws -> Set<String>? {
    if let books = try canon.opt("books") {
        let list = try books.array("canon.books").map { try $0.text("canon.books[]") }
        return Set(list)
    }
    switch try canon.get("type").text("canon.type") {
    case "nt_only":
        return newTestamentBooks
    case "protestant_66":
        return protestant66Books
    default:
        return nil
    }
}

private func parseOmissions(_ rows: [JSONValue]) throws -> [String: OmissionEntry] {
    var out: [String: OmissionEntry] = [:]
    for om in rows {
        let ref = try om.get("ref").text("om.ref")
        let reason = try om.get("reason").text("om.reason")
        let fallback = try om.optString("fallbackAnchor")
        let footnote = try om.opt("inFootnote")?.boolean("om.inFootnote") ?? false
        let note = try om.optString("note")
        out[ref] = OmissionEntry(reason: reason, fallback: fallback, footnote: footnote, note: note)
    }
    return out
}

private func applyChapterOverride(_ maxima: inout MaximaTable, book: String, chapter: Int, count: Int) throws {
    guard chapter >= 1 else {
        throw LinkaverseError("zero or negative override chapter: \(chapter)")
    }
    var counts = maxima[book] ?? []
    if counts.count < chapter {
        counts.append(contentsOf: repeatElement(0, count: chapter - counts.count))
    }
    counts[chapter - 1] = count
    maxima[book] = counts
}

extension LinkaverseEngine {
    static func loadNodes(from data: Data) throws -> [String: CatalogNode] {
        let bundle = try parseJSON(data)
        let version = try bundle.optString("bundleVersion") ?? "1.0.0"
        switch version {
        case "1.0.0":
            return try loadV1(bundle)
        case "2.0.0":
            return try loadV2(bundle)
        default:
            throw LinkaverseError("unsupported bundle version: \(version)")
        }
    }

    private static func loadV1(_ bundle: JSONValue) throws -> [String: CatalogNode] {
        let schemes = try bundle.get("schemes").object("schemes")
        var nodes: [String: CatalogNode] = [:]
        nodes.reserveCapacity(schemes.count)

        for (id, raw) in schemes {
            var maxima: MaximaTable = [:]
            for (book, arr) in try raw.get("maxVerses").object("maxVerses") {
                maxima[book] = try arr.array("maxVerses[\(book)]").map {
                    try $0.nonNegativeInt("maxVerses[\(book)][]")
                }
            }
            nodes[id] = CatalogNode(parent: try raw.optString("basedOn"), maxima: maxima)
        }

        for (id, raw) in schemes {
            guard var node = nodes[id] else { continue }
            let parentId = node.parent ?? id
            guard let parentMaxima = nodes[parentId]?.maxima else {
                throw LinkaverseError("unknown parent scheme: \(parentId)")
            }
            try node.index(try parseV1Rules(try raw.list("mappings")), parentMaxima: parentMaxima)
            node.excluded = try CatalogNode.expandList(try raw.list("ex"), maxima: node.maxima)
            node.absentInParent = try CatalogNode.expandList(try raw.list("ap"), maxima: node.maxima)
            node.omittedParent = try CatalogNode.expandList(try raw.list("op"), maxima: parentMaxima)
            nodes[id] = node
        }

        let profiles = try bundle.get("profiles").object("profiles")
        nodes.reserveCapacity(nodes.count + profiles.count)
        for (id, raw) in profiles {
            let base = try raw.get("base").text("base")
            guard schemes[base] != nil, let baseMaxima = nodes[base]?.maxima else {
                throw LinkaverseError("unknown base scheme: \(base)")
            }
            var node = CatalogNode(parent: base, maxima: baseMaxima)
            if let mvo = try raw.opt("mvo") {
                for (book, changes) in try mvo.object("mvo") {
                    for (chStr, cntVal) in try changes.object("mvo[\(book)]") {
                        guard let ch = Int(chStr) else {
                            throw LinkaverseError("invalid override chapter: \(chStr)")
                        }
                        try applyChapterOverride(
                            &node.maxima,
                            book: book,
                            chapter: ch,
                            count: try cntVal.nonNegativeInt("mvo[\(book)][\(chStr)]")
                        )
                    }
                }
            }
            node.canon = try parseCanon(try raw.get("canon"))
            node.omissions = try parseOmissions(try raw.list("om"))
            node.bridges = try raw.list("br").map { try VerseSpan.parse(try $0.text("br[]")) }
            try node.index(try parseV1Rules(try raw.list("mo")), parentMaxima: baseMaxima)
            guard nodes[id] == nil else {
                throw LinkaverseError("duplicate node: \(id)")
            }
            nodes[id] = node
        }
        return nodes
    }

    private static func loadV2(_ bundle: JSONValue) throws -> [String: CatalogNode] {
        let tables = try bundle.get("tables")

        let chapters: [[Int]] = try tables.list("chapters").map { row in
            try row.array("chapters[]").map { try $0.nonNegativeInt("chapters[][]") }
        }
        let rules: [RuleEntry] = try tables.list("rules").map { try decodeCompactRule($0) }
        let canons: [Set<String>?] = try tables.list("canons").map { try parseCanon($0) }
        let overrides: [[(Int, Int)]] = try tables.list("overrides").map { row in
            let pairs = try row.array("overrides[]")
            guard pairs.count % 2 == 0 else {
                throw LinkaverseError("odd-length compact override delta list")
            }
            var ch = 0
            var decoded: [(Int, Int)] = []
            decoded.reserveCapacity(pairs.count / 2)
            var i = 0
            while i < pairs.count {
                let delta = try pairs[i].nonNegativeInt("overrides.delta")
                guard delta >= 1 else {
                    throw LinkaverseError("non-positive compact override chapter delta")
                }
                ch += delta
                let maximum = try pairs[i + 1].nonNegativeInt("overrides.max")
                decoded.append((ch, maximum))
                i += 2
            }
            return decoded
        }
        let mvoPool: [[(String, Int)]] = try tables.list("mvo").map { row in
            try row.object("mvo[]").map { (book, idxVal) in
                (book, try idxVal.nonNegativeInt("mvo[\(book)]"))
            }
        }
        let bridgeRefs: [VerseSpan] = try tables.list("bridgeRefs").map {
            try VerseSpan.parse(try $0.text("bridgeRefs[]"))
        }
        let brPool: [[VerseSpan]] = try tables.list("br").map { row in
            try row.array("br[]").map {
                try lookup(bridgeRefs, index: try $0.nonNegativeInt("br[][]"))
            }
        }
        let omPool: [[String: OmissionEntry]] = try tables.list("om").map {
            try parseOmissions(try $0.array("om[]"))
        }
        let moPool: [[RuleEntry]] = try tables.list("mo").map { row in
            try row.array("mo[]").map {
                try lookup(rules, index: try $0.nonNegativeInt("mo[][]"))
            }
        }

        let schemes = try bundle.get("schemes").object("schemes")
        var nodes: [String: CatalogNode] = [:]
        nodes.reserveCapacity(schemes.count)

        for (id, raw) in schemes {
            var maxima: MaximaTable = [:]
            for (book, idxVal) in try raw.get("maxVerses").object("maxVerses") {
                maxima[book] = try lookup(chapters, index: try idxVal.nonNegativeInt("maxVerses[\(book)]"))
            }
            nodes[id] = CatalogNode(parent: try raw.optString("basedOn"), maxima: maxima)
        }

        for (id, raw) in schemes {
            guard var node = nodes[id] else { continue }
            let parentId = node.parent ?? id
            guard let parentMaxima = nodes[parentId]?.maxima else {
                throw LinkaverseError("unknown parent scheme: \(parentId)")
            }
            let schemeRules = try raw.list("mappings").map {
                try lookup(rules, index: try $0.nonNegativeInt("mappings[]"))
            }
            try node.index(schemeRules, parentMaxima: parentMaxima)
            node.excluded = try CatalogNode.expandList(try raw.list("ex"), maxima: node.maxima)
            node.absentInParent = try CatalogNode.expandList(try raw.list("ap"), maxima: node.maxima)
            node.omittedParent = try CatalogNode.expandList(try raw.list("op"), maxima: parentMaxima)
            nodes[id] = node
        }

        let profiles = try bundle.get("profiles").object("profiles")
        nodes.reserveCapacity(nodes.count + profiles.count)
        for (id, raw) in profiles {
            let base = try raw.get("base").text("base")
            guard schemes[base] != nil, let baseMaxima = nodes[base]?.maxima else {
                throw LinkaverseError("unknown base scheme: \(base)")
            }
            var node = CatalogNode(parent: base, maxima: baseMaxima)
            node.canon = try lookup(canons, index: try raw.get("canon").nonNegativeInt("canon"))
            if let mvoIdx = try raw.opt("mvo") {
                for (book, ovIdx) in try lookup(mvoPool, index: try mvoIdx.nonNegativeInt("mvo")) {
                    for (ch, cnt) in try lookup(overrides, index: ovIdx) {
                        try applyChapterOverride(&node.maxima, book: book, chapter: ch, count: cnt)
                    }
                }
            }
            if let omIdx = try raw.opt("om") {
                node.omissions = try lookup(omPool, index: try omIdx.nonNegativeInt("om"))
            }
            if let brIdx = try raw.opt("br") {
                node.bridges = try lookup(brPool, index: try brIdx.nonNegativeInt("br"))
            }
            if let moIdx = try raw.opt("mo") {
                try node.index(try lookup(moPool, index: try moIdx.nonNegativeInt("mo")), parentMaxima: baseMaxima)
            }
            guard nodes[id] == nil else {
                throw LinkaverseError("duplicate node: \(id)")
            }
            nodes[id] = node
        }
        return nodes
    }
}
