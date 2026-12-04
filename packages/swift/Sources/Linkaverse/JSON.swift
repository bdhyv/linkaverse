import Foundation

enum JSONValue: Sendable {
    case null
    case bool(Bool)
    case number(String)
    case string(String)
    case array([JSONValue])
    case object([String: JSONValue])

    func object(_ label: String = "object") throws -> [String: JSONValue] {
        guard case .object(let map) = self else {
            throw LinkaverseError("expected JSON object for \(label)")
        }
        return map
    }

    func array(_ label: String = "array") throws -> [JSONValue] {
        guard case .array(let list) = self else {
            throw LinkaverseError("expected JSON array for \(label)")
        }
        return list
    }

    func text(_ label: String = "string") throws -> String {
        guard case .string(let s) = self else {
            throw LinkaverseError("expected JSON string for \(label)")
        }
        return s
    }

    func boolean(_ label: String = "boolean") throws -> Bool {
        guard case .bool(let b) = self else {
            throw LinkaverseError("expected JSON boolean for \(label)")
        }
        return b
    }

    func int(_ label: String = "integer") throws -> Int {
        guard case .number(let raw) = self, let val = Int(raw) else {
            throw LinkaverseError("expected integer for \(label)")
        }
        return val
    }

    func nonNegativeInt(_ label: String = "integer") throws -> Int {
        let v = try int(label)
        guard v >= 0 else {
            throw LinkaverseError("expected non-negative integer for \(label)")
        }
        return v
    }

    func get(_ key: String) throws -> JSONValue {
        guard let val = try object()[key] else {
            throw LinkaverseError("missing field \(key)")
        }
        return val
    }

    func opt(_ key: String) throws -> JSONValue? {
        guard let val = try object()[key] else { return nil }
        if case .null = val { return nil }
        return val
    }

    func list(_ key: String) throws -> [JSONValue] {
        guard let val = try opt(key) else { return [] }
        return try val.array(key)
    }

    func optString(_ key: String) throws -> String? {
        try opt(key)?.text(key)
    }
}

private struct JSONParser {
    let bytes: [UInt8]
    var idx: Int = 0

    init(_ data: Data) {
        self.bytes = Array(data)
    }

    mutating func parse() throws -> JSONValue {
        let value = try parseValue(depth: 0)
        skipSpace()
        guard idx == bytes.count else {
            throw LinkaverseError("trailing JSON input")
        }
        return value
    }

    mutating func skipSpace() {
        while idx < bytes.count {
            switch bytes[idx] {
            case 32, 9, 10, 13: idx += 1
            default: return
            }
        }
    }

    mutating func consume(_ literal: [UInt8]) -> Bool {
        guard idx + literal.count <= bytes.count else { return false }
        for i in 0..<literal.count where bytes[idx + i] != literal[i] {
            return false
        }
        idx += literal.count
        return true
    }

    mutating func expect(_ byte: UInt8) throws {
        guard idx < bytes.count && bytes[idx] == byte else {
            throw LinkaverseError("unexpected JSON token")
        }
        idx += 1
    }

    mutating func parseValue(depth: Int) throws -> JSONValue {
        guard depth <= 128 else {
            throw LinkaverseError("JSON nesting too deep")
        }
        skipSpace()
        guard idx < bytes.count else {
            throw LinkaverseError("unexpected end of JSON")
        }
        switch bytes[idx] {
        case 110: // 'n'
            guard consume([110, 117, 108, 108]) else { throw LinkaverseError("invalid literal") }
            return .null
        case 116: // 't'
            guard consume([116, 114, 117, 101]) else { throw LinkaverseError("invalid literal") }
            return .bool(true)
        case 102: // 'f'
            guard consume([102, 97, 108, 115, 101]) else { throw LinkaverseError("invalid literal") }
            return .bool(false)
        case 34: // '"'
            return .string(try parseString())
        case 91: // '['
            idx += 1
            var items: [JSONValue] = []
            skipSpace()
            if idx < bytes.count && bytes[idx] == 93 {
                idx += 1
                return .array(items)
            }
            while true {
                items.append(try parseValue(depth: depth + 1))
                skipSpace()
                guard idx < bytes.count else { throw LinkaverseError("unterminated JSON array") }
                if bytes[idx] == 93 {
                    idx += 1
                    return .array(items)
                }
                try expect(44) // ','
            }
        case 123: // '{'
            idx += 1
            var map: [String: JSONValue] = [:]
            skipSpace()
            if idx < bytes.count && bytes[idx] == 125 {
                idx += 1
                return .object(map)
            }
            while true {
                skipSpace()
                let key = try parseString()
                skipSpace()
                try expect(58) // ':'
                let val = try parseValue(depth: depth + 1)
                guard map.updateValue(val, forKey: key) == nil else {
                    throw LinkaverseError("duplicate JSON key: \(key)")
                }
                skipSpace()
                guard idx < bytes.count else { throw LinkaverseError("unterminated JSON object") }
                if bytes[idx] == 125 {
                    idx += 1
                    return .object(map)
                }
                try expect(44) // ','
            }
        default:
            return try parseNumber()
        }
    }

    mutating func parseDigits() throws {
        let start = idx
        while idx < bytes.count && bytes[idx] >= 48 && bytes[idx] <= 57 {
            idx += 1
        }
        guard idx > start else {
            throw LinkaverseError("expected JSON digit")
        }
    }

    mutating func parseNumber() throws -> JSONValue {
        let start = idx
        if idx < bytes.count && bytes[idx] == 45 { // '-'
            idx += 1
        }
        if idx < bytes.count && bytes[idx] == 48 { // '0'
            idx += 1
        } else {
            try parseDigits()
        }
        if idx < bytes.count && bytes[idx] == 46 { // '.'
            idx += 1
            try parseDigits()
        }
        if idx < bytes.count && (bytes[idx] == 101 || bytes[idx] == 69) { // 'e' / 'E'
            idx += 1
            if idx < bytes.count && (bytes[idx] == 43 || bytes[idx] == 45) {
                idx += 1
            }
            try parseDigits()
        }
        let s = String(decoding: bytes[start..<idx], as: UTF8.self)
        return .number(s)
    }

    mutating func parseHex4() throws -> UInt16 {
        guard idx + 4 <= bytes.count else {
            throw LinkaverseError("truncated unicode escape")
        }
        var value: UInt16 = 0
        for _ in 0..<4 {
            let b = bytes[idx]
            idx += 1
            let digit: UInt16
            switch b {
            case 48...57: digit = UInt16(b - 48)
            case 65...70: digit = UInt16(b - 55)
            case 97...102: digit = UInt16(b - 87)
            default: throw LinkaverseError("invalid unicode escape")
            }
            value = (value << 4) | digit
        }
        return value
    }

    mutating func parseString() throws -> String {
        try expect(34) // '"'
        var out: [UInt8] = []
        while idx < bytes.count {
            let start = idx
            while idx < bytes.count {
                let b = bytes[idx]
                if b == 34 || b == 92 || b < 32 { break }
                idx += 1
            }
            if idx > start {
                out.append(contentsOf: bytes[start..<idx])
            }
            guard idx < bytes.count else {
                throw LinkaverseError("unterminated JSON string")
            }
            let b = bytes[idx]
            if b == 34 {
                idx += 1
                guard let s = String(bytes: out, encoding: .utf8) else {
                    throw LinkaverseError("invalid UTF-8 in JSON string")
                }
                return s
            }
            guard b == 92 else {
                throw LinkaverseError("unescaped control character in JSON string")
            }
            idx += 1
            guard idx < bytes.count else {
                throw LinkaverseError("truncated escape in JSON string")
            }
            let esc = bytes[idx]
            idx += 1
            switch esc {
            case 34: out.append(34)   // '"'
            case 92: out.append(92)   // '\\'
            case 47: out.append(47)   // '/'
            case 98: out.append(8)    // '\b'
            case 102: out.append(12)  // '\f'
            case 110: out.append(10)  // '\n'
            case 114: out.append(13)  // '\r'
            case 116: out.append(9)   // '\t'
            case 117: // 'u'
                let first = try parseHex4()
                let codePoint: UInt32
                if first >= 0xD800 && first <= 0xDBFF {
                    try expect(92)
                    try expect(117)
                    let second = try parseHex4()
                    guard second >= 0xDC00 && second <= 0xDFFF else {
                        throw LinkaverseError("invalid low surrogate")
                    }
                    codePoint = 0x10000 + ((UInt32(first) - 0xD800) << 10) + (UInt32(second) - 0xDC00)
                } else {
                    codePoint = UInt32(first)
                }
                guard let scalar = UnicodeScalar(codePoint) else {
                    throw LinkaverseError("invalid unicode scalar")
                }
                out.append(contentsOf: String(scalar).utf8)
            default:
                throw LinkaverseError("unknown JSON escape")
            }
        }
        throw LinkaverseError("unterminated JSON string")
    }
}

func parseJSON(_ data: Data) throws -> JSONValue {
    var parser = JSONParser(data)
    return try parser.parse()
}
