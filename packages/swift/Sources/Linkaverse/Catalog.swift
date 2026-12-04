import Foundation
#if canImport(CoreFoundation)
import CoreFoundation
#endif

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

    static func expandList(_ refs: [String], maxima: MaximaTable) throws -> Set<VersePoint> {
        var pts = Set<VersePoint>()
        for raw in refs {
            for pt in try VerseSpan.parse(raw).expand(maxima: maxima) {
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

func strictJSONBool(_ value: Any) -> Bool? {
    #if canImport(CoreFoundation) && !os(Linux)
    if let num = value as? NSNumber, CFGetTypeID(num) == CFBooleanGetTypeID() {
        return num.boolValue
    }
    return nil
    #else
    return value as? Bool
    #endif
}

func strictJSONInt(_ value: Any) -> Int? {
    if strictJSONBool(value) != nil { return nil }
    if let i = value as? Int { return i }
    return nil
}

private func asDict(_ value: Any?, label: String) throws -> [String: Any] {
    guard let dict = value as? [String: Any] else {
        throw LinkaverseError("expected JSON object for \(label)")
    }
    return dict
}

private func asArray(_ value: Any?, label: String) throws -> [Any] {
    guard let arr = value as? [Any] else {
        throw LinkaverseError("expected JSON array for \(label)")
    }
    return arr
}

private func asString(_ value: Any?, label: String) throws -> String {
    guard let s = value as? String else {
        throw LinkaverseError("expected JSON string for \(label)")
    }
    return s
}

private func asOptionalString(_ value: Any?, label: String) throws -> String? {
    guard let v = value, !(v is NSNull) else { return nil }
    return try asString(v, label: label)
}

private func asOptionalStringList(_ value: Any?, label: String) throws -> [String] {
    guard let v = value, !(v is NSNull) else { return [] }
    return try asArray(v, label: label).map { try asString($0, label: label) }
}

private func asNonNegativeInt(_ value: Any?, label: String) throws -> Int {
    guard let v = value, let i = strictJSONInt(v), i >= 0 else {
        throw LinkaverseError("expected non-negative integer for \(label)")
    }
    return i
}

private func asInt(_ value: Any?, label: String) throws -> Int {
    guard let v = value, let i = strictJSONInt(v) else {
        throw LinkaverseError("expected integer for \(label)")
    }
    return i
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

private func decodeCompactRule(_ raw: Any) throws -> RuleEntry {
    let items = try asArray(raw, label: "compact rule")
    if items.count == 3 {
        return RuleEntry(
            source: try asString(items[0], label: "rule.s"),
            target: try asString(items[1], label: "rule.t"),
            kind: try asString(items[2], label: "rule.k"),
            note: nil
        )
    }
    if items.count == 7 || items.count == 8 {
        let book = try asString(items[0], label: "rule.book")
        let chapter = try asInt(items[1], label: "rule.chapter")
        let vs = try asInt(items[2], label: "rule.vs")
        let ve = try asInt(items[3], label: "rule.ve")
        let co = try asInt(items[4], label: "rule.co")
        let vo = try asInt(items[5], label: "rule.vo")
        let kind = try asString(items[6], label: "rule.kind")
        let targetBook = items.count == 8 ? try asString(items[7], label: "rule.targetBook") : book
        return RuleEntry(
            source: try formatCompactRange(book: book, chapter: chapter, first: vs, last: ve),
            target: try formatCompactRange(book: targetBook, chapter: chapter + co, first: vs + vo, last: ve + vo),
            kind: kind,
            note: nil
        )
    }
    throw LinkaverseError("invalid compact rule tuple length: \(items.count)")
}

private func parseV1Rules(_ value: Any?, label: String) throws -> [RuleEntry] {
    guard let v = value, !(v is NSNull) else { return [] }
    return try asArray(v, label: label).map { item in
        let d = try asDict(item, label: label)
        return RuleEntry(
            source: try asString(d["s"], label: "\(label).s"),
            target: try asString(d["t"], label: "\(label).t"),
            kind: try asString(d["k"], label: "\(label).k"),
            note: try asOptionalString(d["n"], label: "\(label).n")
        )
    }
}

private func parseCanon(_ value: Any?) throws -> Set<String>? {
    let canon = try asDict(value, label: "canon")
    if let rawBooks = canon["books"], !(rawBooks is NSNull) {
        let list = try asArray(rawBooks, label: "canon.books").map { try asString($0, label: "canon.books[]") }
        return Set(list)
    }
    switch try asString(canon["type"], label: "canon.type") {
    case "nt_only":
        return newTestamentBooks
    case "protestant_66":
        return protestant66Books
    default:
        return nil
    }
}

private func parseOmissions(_ value: Any?, label: String) throws -> [String: OmissionEntry] {
    guard let v = value, !(v is NSNull) else { return [:] }
    var out: [String: OmissionEntry] = [:]
    for item in try asArray(v, label: label) {
        let d = try asDict(item, label: label)
        let ref = try asString(d["ref"], label: "om.ref")
        let reason = try asString(d["reason"], label: "om.reason")
        let fallback = try asOptionalString(d["fallbackAnchor"], label: "om.fallbackAnchor")
        let footnote: Bool
        if let rawFn = d["inFootnote"], !(rawFn is NSNull) {
            guard let b = strictJSONBool(rawFn) else {
                throw LinkaverseError("expected boolean for om.inFootnote")
            }
            footnote = b
        } else {
            footnote = false
        }
        let note = try asOptionalString(d["note"], label: "om.note")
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
        let parsed: Any
        do {
            parsed = try JSONSerialization.jsonObject(with: data, options: [])
        } catch {
            throw LinkaverseError("invalid bundle JSON: \(error)")
        }
        let bundle = try asDict(parsed, label: "bundle")
        let version = try asOptionalString(bundle["bundleVersion"], label: "bundleVersion") ?? "1.0.0"
        switch version {
        case "1.0.0":
            return try loadV1(bundle)
        case "2.0.0":
            return try loadV2(bundle)
        default:
            throw LinkaverseError("unsupported bundle version: \(version)")
        }
    }

    private static func loadV1(_ bundle: [String: Any]) throws -> [String: CatalogNode] {
        let schemes = try asDict(bundle["schemes"], label: "schemes")
        var nodes: [String: CatalogNode] = [:]
        nodes.reserveCapacity(schemes.count)

        for (id, rawVal) in schemes {
            let raw = try asDict(rawVal, label: "scheme[\(id)]")
            let rawMax = try asDict(raw["maxVerses"], label: "scheme[\(id)].maxVerses")
            var maxima: MaximaTable = [:]
            for (book, arrVal) in rawMax {
                maxima[book] = try asArray(arrVal, label: "maxVerses[\(book)]")
                    .map { try asNonNegativeInt($0, label: "maxVerses[\(book)][]") }
            }
            nodes[id] = CatalogNode(
                parent: try asOptionalString(raw["basedOn"], label: "basedOn"),
                maxima: maxima
            )
        }

        for (id, rawVal) in schemes {
            let raw = try asDict(rawVal, label: "scheme[\(id)]")
            guard var node = nodes[id] else { continue }
            let parentId = node.parent ?? id
            guard let parentMaxima = nodes[parentId]?.maxima else {
                throw LinkaverseError("unknown parent scheme: \(parentId)")
            }
            let rules = try parseV1Rules(raw["mappings"], label: "scheme[\(id)].mappings")
            try node.index(rules, parentMaxima: parentMaxima)
            node.excluded = try CatalogNode.expandList(asOptionalStringList(raw["ex"], label: "ex"), maxima: node.maxima)
            node.absentInParent = try CatalogNode.expandList(asOptionalStringList(raw["ap"], label: "ap"), maxima: node.maxima)
            node.omittedParent = try CatalogNode.expandList(asOptionalStringList(raw["op"], label: "op"), maxima: parentMaxima)
            nodes[id] = node
        }

        let profiles = try asDict(bundle["profiles"], label: "profiles")
        nodes.reserveCapacity(nodes.count + profiles.count)
        for (id, rawVal) in profiles {
            let raw = try asDict(rawVal, label: "profile[\(id)]")
            let base = try asString(raw["base"], label: "profile[\(id)].base")
            guard schemes[base] != nil, let baseMaxima = nodes[base]?.maxima else {
                throw LinkaverseError("unknown base scheme: \(base)")
            }
            var node = CatalogNode(parent: base, maxima: baseMaxima)
            if let rawMvo = raw["mvo"], !(rawMvo is NSNull) {
                for (book, chObj) in try asDict(rawMvo, label: "mvo") {
                    for (chStr, cntVal) in try asDict(chObj, label: "mvo[\(book)]") {
                        guard let ch = Int(chStr) else {
                            throw LinkaverseError("invalid override chapter: \(chStr)")
                        }
                        try applyChapterOverride(
                            &node.maxima,
                            book: book,
                            chapter: ch,
                            count: try asNonNegativeInt(cntVal, label: "mvo[\(book)][\(chStr)]")
                        )
                    }
                }
            }
            node.canon = try parseCanon(raw["canon"])
            node.omissions = try parseOmissions(raw["om"], label: "om")
            node.bridges = try asOptionalStringList(raw["br"], label: "br").map { try VerseSpan.parse($0) }
            let mo = try parseV1Rules(raw["mo"], label: "mo")
            try node.index(mo, parentMaxima: baseMaxima)
            guard nodes[id] == nil else {
                throw LinkaverseError("duplicate node: \(id)")
            }
            nodes[id] = node
        }
        return nodes
    }

    private static func loadV2(_ bundle: [String: Any]) throws -> [String: CatalogNode] {
        let tables = try asDict(bundle["tables"], label: "tables")

        let chapters: [[Int]] = try (tables["chapters"].map { try asArray($0, label: "tables.chapters") } ?? []).map {
            try asArray($0, label: "chapters[]").map { try asNonNegativeInt($0, label: "chapters[][]") }
        }
        let rules: [RuleEntry] = try (tables["rules"].map { try asArray($0, label: "tables.rules") } ?? []).map {
            try decodeCompactRule($0)
        }
        let canons: [Set<String>?] = try (tables["canons"].map { try asArray($0, label: "tables.canons") } ?? []).map {
            try parseCanon($0)
        }
        let overrides: [[(Int, Int)]] = try (tables["overrides"].map { try asArray($0, label: "tables.overrides") } ?? []).map { rawRow in
            let pairs = try asArray(rawRow, label: "overrides[]")
            guard pairs.count % 2 == 0 else {
                throw LinkaverseError("odd-length compact override delta list")
            }
            var ch = 0
            var decoded: [(Int, Int)] = []
            decoded.reserveCapacity(pairs.count / 2)
            var i = 0
            while i < pairs.count {
                let delta = try asNonNegativeInt(pairs[i], label: "overrides.delta")
                guard delta >= 1 else {
                    throw LinkaverseError("non-positive compact override chapter delta")
                }
                ch += delta
                let maximum = try asNonNegativeInt(pairs[i + 1], label: "overrides.max")
                decoded.append((ch, maximum))
                i += 2
            }
            return decoded
        }
        let mvoPool: [[(String, Int)]] = try (tables["mvo"].map { try asArray($0, label: "tables.mvo") } ?? []).map { rawMap in
            try asDict(rawMap, label: "mvo[]").map { (book, idxVal) in
                (book, try asNonNegativeInt(idxVal, label: "mvo[\(book)]"))
            }
        }
        let bridgeRefs: [VerseSpan] = try (tables["bridgeRefs"].map { try asArray($0, label: "tables.bridgeRefs") } ?? []).map {
            try VerseSpan.parse(try asString($0, label: "bridgeRefs[]"))
        }
        let brPool: [[VerseSpan]] = try (tables["br"].map { try asArray($0, label: "tables.br") } ?? []).map { rawIds in
            try asArray(rawIds, label: "br[]").map {
                try lookup(bridgeRefs, index: try asNonNegativeInt($0, label: "br[][]"))
            }
        }
        let omPool: [[String: OmissionEntry]] = try (tables["om"].map { try asArray($0, label: "tables.om") } ?? []).map {
            try parseOmissions($0, label: "tables.om[]")
        }
        let moPool: [[RuleEntry]] = try (tables["mo"].map { try asArray($0, label: "tables.mo") } ?? []).map { rawIds in
            try asArray(rawIds, label: "mo[]").map {
                try lookup(rules, index: try asNonNegativeInt($0, label: "mo[][]"))
            }
        }

        let schemes = try asDict(bundle["schemes"], label: "schemes")
        var nodes: [String: CatalogNode] = [:]
        nodes.reserveCapacity(schemes.count)

        for (id, rawVal) in schemes {
            let raw = try asDict(rawVal, label: "scheme[\(id)]")
            let rawMax = try asDict(raw["maxVerses"], label: "scheme[\(id)].maxVerses")
            var maxima: MaximaTable = [:]
            for (book, idxVal) in rawMax {
                maxima[book] = try lookup(chapters, index: try asNonNegativeInt(idxVal, label: "maxVerses[\(book)]"))
            }
            nodes[id] = CatalogNode(
                parent: try asOptionalString(raw["basedOn"], label: "basedOn"),
                maxima: maxima
            )
        }

        for (id, rawVal) in schemes {
            let raw = try asDict(rawVal, label: "scheme[\(id)]")
            guard var node = nodes[id] else { continue }
            let parentId = node.parent ?? id
            guard let parentMaxima = nodes[parentId]?.maxima else {
                throw LinkaverseError("unknown parent scheme: \(parentId)")
            }
            let mappingIds: [Any]
            if let rawMappings = raw["mappings"], !(rawMappings is NSNull) {
                mappingIds = try asArray(rawMappings, label: "mappings")
            } else {
                mappingIds = []
            }
            let schemeRules = try mappingIds.map { try lookup(rules, index: try asNonNegativeInt($0, label: "mappings[]")) }
            try node.index(schemeRules, parentMaxima: parentMaxima)
            node.excluded = try CatalogNode.expandList(asOptionalStringList(raw["ex"], label: "ex"), maxima: node.maxima)
            node.absentInParent = try CatalogNode.expandList(asOptionalStringList(raw["ap"], label: "ap"), maxima: node.maxima)
            node.omittedParent = try CatalogNode.expandList(asOptionalStringList(raw["op"], label: "op"), maxima: parentMaxima)
            nodes[id] = node
        }

        let profiles = try asDict(bundle["profiles"], label: "profiles")
        nodes.reserveCapacity(nodes.count + profiles.count)
        for (id, rawVal) in profiles {
            let raw = try asDict(rawVal, label: "profile[\(id)]")
            let base = try asString(raw["base"], label: "profile[\(id)].base")
            guard schemes[base] != nil, let baseMaxima = nodes[base]?.maxima else {
                throw LinkaverseError("unknown base scheme: \(base)")
            }
            var node = CatalogNode(parent: base, maxima: baseMaxima)
            node.canon = try lookup(canons, index: try asNonNegativeInt(raw["canon"], label: "canon"))
            if let mvoVal = raw["mvo"], !(mvoVal is NSNull) {
                for (book, ovIdx) in try lookup(mvoPool, index: try asNonNegativeInt(mvoVal, label: "mvo")) {
                    for (ch, cnt) in try lookup(overrides, index: ovIdx) {
                        try applyChapterOverride(&node.maxima, book: book, chapter: ch, count: cnt)
                    }
                }
            }
            if let omVal = raw["om"], !(omVal is NSNull) {
                node.omissions = try lookup(omPool, index: try asNonNegativeInt(omVal, label: "om"))
            }
            if let brVal = raw["br"], !(brVal is NSNull) {
                node.bridges = try lookup(brPool, index: try asNonNegativeInt(brVal, label: "br"))
            }
            if let moVal = raw["mo"], !(moVal is NSNull) {
                let moRules = try lookup(moPool, index: try asNonNegativeInt(moVal, label: "mo"))
                try node.index(moRules, parentMaxima: baseMaxima)
            }
            guard nodes[id] == nil else {
                throw LinkaverseError("duplicate node: \(id)")
            }
            nodes[id] = node
        }
        return nodes
    }
}
