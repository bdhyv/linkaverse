import Foundation

typealias MaximaTable = [String: [Int]]

struct VersePoint: Equatable, Hashable, Comparable, CustomStringConvertible, Sendable {
    let book: String
    let chapter: Int
    let verse: Int
    let part: String

    var whole: VersePoint {
        part.isEmpty ? self : VersePoint(book: book, chapter: chapter, verse: verse, part: "")
    }

    var description: String {
        "\(book) \(chapter):\(verse)\(part)"
    }

    static func < (lhs: VersePoint, rhs: VersePoint) -> Bool {
        if lhs.book != rhs.book { return lhs.book < rhs.book }
        if lhs.chapter != rhs.chapter { return lhs.chapter < rhs.chapter }
        if lhs.verse != rhs.verse { return lhs.verse < rhs.verse }
        return lhs.part < rhs.part
    }
}

struct VerseSpan: Equatable, Hashable, CustomStringConvertible, Sendable {
    let start: VersePoint
    let end: VersePoint

    var description: String {
        if start == end {
            return start.description
        }
        if start.chapter != end.chapter {
            return "\(start.description)-\(end.chapter):\(end.verse)\(end.part)"
        }
        return "\(start.description)-\(end.verse)\(end.part)"
    }

    func containsMarker(_ p: VersePoint) -> Bool {
        p.book == start.book
            && p.chapter == start.chapter
            && p.chapter == end.chapter
            && p.verse >= start.verse
            && p.verse <= end.verse
    }

    static func parse(_ raw: String) throws -> VerseSpan {
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard let spaceIdx = trimmed.firstIndex(where: { $0.isWhitespace }) else {
            throw LinkaverseError("expected BOOK chapter:verse")
        }
        let book = String(trimmed[..<spaceIdx])
        guard book.count == 3,
              book.utf8.allSatisfy({ ($0 >= 65 && $0 <= 90) || ($0 >= 48 && $0 <= 57) }) else {
            throw LinkaverseError("invalid book ID: \(book)")
        }

        let coords = trimmed[spaceIdx...].drop(while: { $0.isWhitespace })
        if coords.isEmpty {
            throw LinkaverseError("missing verse coordinates")
        }

        func parseNumber(_ s: Substring) throws -> Int {
            guard !s.isEmpty, s.utf8.allSatisfy({ $0 >= 48 && $0 <= 57 }), let val = Int(s) else {
                throw LinkaverseError("invalid coordinate number: \(s)")
            }
            return val
        }

        func parseEndpoint(_ s: Substring, defaultChapter: Int?) throws -> VersePoint {
            let chapter: Int
            let vs: Substring
            if let colon = s.firstIndex(of: ":") {
                chapter = try parseNumber(s[..<colon])
                vs = s[s.index(after: colon)...]
            } else {
                guard let defCh = defaultChapter else {
                    throw LinkaverseError("missing chapter in \(s)")
                }
                chapter = defCh
                vs = s
            }
            guard chapter >= 1 else {
                throw LinkaverseError("chapter must be positive")
            }
            let digitEnd = vs.firstIndex(where: { c in
                guard let ascii = c.asciiValue else { return true }
                return ascii < 48 || ascii > 57
            }) ?? vs.endIndex
            let verse = try parseNumber(vs[..<digitEnd])
            let partSub = vs[digitEnd...]
            guard partSub.utf8.allSatisfy({ $0 >= 97 && $0 <= 122 }) else {
                throw LinkaverseError("invalid verse part: \(partSub)")
            }
            return VersePoint(book: book, chapter: chapter, verse: verse, part: String(partSub))
        }

        let start: VersePoint
        let end: VersePoint
        if let dash = coords.firstIndex(of: "-") {
            start = try parseEndpoint(coords[..<dash], defaultChapter: nil)
            end = try parseEndpoint(coords[coords.index(after: dash)...], defaultChapter: start.chapter)
        } else {
            start = try parseEndpoint(coords, defaultChapter: nil)
            end = start
        }

        if end.chapter < start.chapter
            || (end.chapter == start.chapter && end.verse < start.verse)
            || (end.chapter == start.chapter && end.verse == start.verse
                && !start.part.isEmpty && !end.part.isEmpty && end.part < start.part) {
            throw LinkaverseError("reversed range: \(raw)")
        }

        return VerseSpan(start: start, end: end)
    }

    func expand(maxima: MaximaTable) throws -> [VersePoint] {
        if start.chapter != end.chapter {
            guard let counts = maxima[start.book], counts.count >= end.chapter else {
                throw LinkaverseError("missing chapter bounds for \(description)")
            }
        }
        var points: [VersePoint] = []
        for ch in start.chapter...end.chapter {
            let first = (ch == start.chapter) ? start.verse : 1
            let last: Int
            if ch == end.chapter {
                last = end.verse
            } else {
                guard let counts = maxima[start.book], ch - 1 < counts.count else {
                    throw LinkaverseError("missing chapter bounds for \(description)")
                }
                last = counts[ch - 1]
            }
            if first <= last {
                for v in first...last {
                    let part: String
                    if ch == start.chapter && v == start.verse {
                        part = start.part
                    } else if ch == end.chapter && v == end.verse {
                        part = end.part
                    } else {
                        part = ""
                    }
                    points.append(VersePoint(book: start.book, chapter: ch, verse: v, part: part))
                }
            }
        }
        return points
    }
}

func coalesceSpans(_ points: [VersePoint]) -> [VerseSpan] {
    var seen = Set<VersePoint>()
    var spans: [VerseSpan] = []
    for p in points {
        if !seen.insert(p).inserted {
            continue
        }
        if let last = spans.last,
           last.end.book == p.book,
           last.end.chapter == p.chapter,
           last.end.verse + 1 == p.verse,
           last.start.part.isEmpty,
           last.end.part.isEmpty,
           p.part.isEmpty {
            spans[spans.count - 1] = VerseSpan(start: last.start, end: p)
        } else {
            spans.append(VerseSpan(start: p, end: p))
        }
    }
    return spans
}
