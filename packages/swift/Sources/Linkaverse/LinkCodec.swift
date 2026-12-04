import Foundation

public extension PassageLink {
    /// Format as a canonical `linkaverse:v1/<source>/<sourceRef>[?target=<target>]` URI (`spec/link-format.md`).
    func formatURI() throws -> String {
        guard version == 1 else {
            throw LinkaverseError("unsupported link version: \(version)")
        }
        let valid = try Self.validate(source: source, sourceRef: sourceRef, target: target)
        let base = "linkaverse:v1/\(encodeRFC3986(valid.source))/\(encodeRFC3986(valid.sourceRef))"
        if let target = valid.target {
            return "\(base)?target=\(encodeRFC3986(target))"
        }
        return base
    }

    /// Parse and validate a `linkaverse:v1` URI (`spec/link-format.md`).
    static func parseURI(_ uri: String) throws -> PassageLink {
        guard !uri.isEmpty else {
            throw LinkaverseError("URI must be non-empty")
        }
        guard !uri.contains("#") else {
            throw LinkaverseError("fragment identifiers are not allowed in linkaverse v1 URIs")
        }
        guard let colon = uri.firstIndex(of: ":"), colon > uri.startIndex else {
            throw LinkaverseError("missing URI scheme")
        }
        let scheme = uri[..<colon]
        guard scheme.lowercased() == "linkaverse" else {
            throw LinkaverseError("unsupported URI scheme: \(scheme)")
        }
        let rest = uri[uri.index(after: colon)...]
        guard !rest.hasPrefix("//") else {
            throw LinkaverseError("authority component is not allowed in linkaverse v1 URIs")
        }

        let pathPart: Substring
        let queryPart: Substring?
        if let qIdx = rest.firstIndex(of: "?") {
            pathPart = rest[..<qIdx]
            queryPart = rest[rest.index(after: qIdx)...]
        } else {
            pathPart = rest
            queryPart = nil
        }

        let segments = pathPart.split(separator: "/", omittingEmptySubsequences: false)
        guard segments.count == 3 else {
            throw LinkaverseError("expected linkaverse:v1/<source>/<sourceRef>")
        }
        guard segments[0] == "v1" else {
            throw LinkaverseError("unsupported link version segment: \(segments[0])")
        }

        let source = try decodePercent(String(segments[1]), label: "source")
        let sourceRef = try decodePercent(String(segments[2]), label: "sourceRef")

        var target: String? = nil
        if let query = queryPart {
            guard !query.isEmpty else {
                throw LinkaverseError("empty query string is not allowed")
            }
            var seen = Set<String>()
            for pair in query.split(separator: "&", omittingEmptySubsequences: false) {
                guard let eq = pair.firstIndex(of: "=") else {
                    throw LinkaverseError("malformed query parameter: \(pair)")
                }
                let key = try decodePercent(String(pair[..<eq]), label: "query key")
                guard key == "target" else {
                    throw LinkaverseError("unknown query parameter: \(key)")
                }
                guard seen.insert(key).inserted else {
                    throw LinkaverseError("repeated query parameter: target")
                }
                let val = try decodePercent(String(pair[pair.index(after: eq)...]), label: "target")
                guard !val.isEmpty else {
                    throw LinkaverseError("target query parameter must not be empty")
                }
                target = val
            }
        }

        return try validate(source: source, sourceRef: sourceRef, target: target)
    }

    /// Parse and validate a `linkaverse:v1` JSON object (`spec/link-format.md`).
    static func parseJSONObject(_ data: Data) throws -> PassageLink {
        let obj: Any
        do {
            obj = try JSONSerialization.jsonObject(with: data, options: [])
        } catch {
            throw LinkaverseError("invalid link JSON: \(error)")
        }
        guard let dict = obj as? [String: Any] else {
            throw LinkaverseError("link payload must be a JSON object")
        }
        let allowed: Set<String> = ["version", "source", "sourceRef", "target"]
        for key in dict.keys where !allowed.contains(key) {
            throw LinkaverseError("unknown link field: \(key)")
        }
        guard let versionVal = dict["version"], let ver = strictJSONInt(versionVal), ver == 1 else {
            throw LinkaverseError("unsupported or missing version")
        }
        guard let source = dict["source"] as? String,
              let sourceRef = dict["sourceRef"] as? String else {
            throw LinkaverseError("fields 'source' and 'sourceRef' are required strings")
        }
        if let rawTarget = dict["target"] {
            guard let target = rawTarget as? String, !target.isEmpty else {
                throw LinkaverseError("target must be omitted rather than null or empty")
            }
            return try validate(source: source, sourceRef: sourceRef, target: target)
        }
        return try validate(source: source, sourceRef: sourceRef, target: nil)
    }

    private static func isValidID(_ id: String) -> Bool {
        let bytes = Array(id.utf8)
        guard let first = bytes.first else { return false }
        let isFirst = (first >= 97 && first <= 122) || (first >= 48 && first <= 57)
        guard isFirst else { return false }
        return bytes.allSatisfy { b in
            (b >= 97 && b <= 122) || (b >= 48 && b <= 57) || b == 95 || b == 45
        }
    }

    private static func validate(source: String, sourceRef: String, target: String?) throws -> PassageLink {
        guard isValidID(source) else {
            throw LinkaverseError("invalid source ID: \(source)")
        }
        let normalized = try VerseSpan.parse(sourceRef).description
        guard normalized == sourceRef else {
            throw LinkaverseError("sourceRef must be normalized (expected \(normalized), got \(sourceRef))")
        }
        if let target {
            guard isValidID(target) else {
                throw LinkaverseError("invalid target ID: \(target)")
            }
            return PassageLink(version: 1, source: source, sourceRef: sourceRef, target: target)
        }
        return PassageLink(version: 1, source: source, sourceRef: sourceRef, target: nil)
    }
}

private func isUnreservedRFC3986(_ byte: UInt8) -> Bool {
    (byte >= 65 && byte <= 90)      // A-Z
        || (byte >= 97 && byte <= 122)  // a-z
        || (byte >= 48 && byte <= 57)   // 0-9
        || byte == 45 || byte == 46 || byte == 95 || byte == 126 // - . _ ~
}

private func encodeRFC3986(_ value: String) -> String {
    let hex: [Character] = Array("0123456789ABCDEF")
    var out = String()
    out.reserveCapacity(value.utf8.count)
    for b in value.utf8 {
        if isUnreservedRFC3986(b) {
            out.append(Character(UnicodeScalar(b)))
        } else {
            out.append("%")
            out.append(hex[Int(b >> 4)])
            out.append(hex[Int(b & 0x0F)])
        }
    }
    return out
}

private func hexVal(_ byte: UInt8) -> UInt8? {
    switch byte {
    case 48...57: return byte - 48
    case 65...70: return byte - 55
    case 97...102: return byte - 87
    default: return nil
    }
}

private func decodePercent(_ raw: String, label: String) throws -> String {
    let bytes = Array(raw.utf8)
    var decoded: [UInt8] = []
    decoded.reserveCapacity(bytes.count)
    var i = 0
    while i < bytes.count {
        if bytes[i] == 37 { // '%'
            guard i + 2 < bytes.count,
                  let hi = hexVal(bytes[i + 1]),
                  let lo = hexVal(bytes[i + 2]) else {
                throw LinkaverseError("malformed percent-escape in \(label)")
            }
            decoded.append((hi << 4) | lo)
            i += 3
        } else {
            decoded.append(bytes[i])
            i += 1
        }
    }
    guard let s = String(bytes: decoded, encoding: .utf8) else {
        throw LinkaverseError("invalid UTF-8 percent-encoding in \(label)")
    }
    return s
}
