import Foundation

/// Errors thrown when loading a bundle, parsing a reference or link, or resolving a reference.
public struct LinkaverseError: Error, Equatable, CustomStringConvertible, Sendable {
    public let message: String

    public init(_ message: String) {
        self.message = message
    }

    public var description: String { message }
}

/// Resolution status returned by `LinkaverseEngine.resolve(_:from:to:)`.
public enum ResolutionStatus: String, Equatable, Hashable, Codable, Sendable {
    case exact
    case renumbered
    case partial
    case split
    case merged
    case unmapped
    case absentCanon = "absent_canon"
    case absentTextualVariant = "absent_textual_variant"
}

/// Single step along the ancestry path between source and target nodes.
public struct Hop: Equatable, Hashable, Codable, Sendable {
    public let from: String
    public let to: String
    public let ref: String

    public init(from: String, to: String, ref: String) {
        self.from = from
        self.to = to
        self.ref = ref
    }
}

/// Neighboring context anchor offered when a verse is omitted in the target translation.
public struct Fallback: Equatable, Hashable, Codable, Sendable {
    public let ref: String
    public let kind: String
    public let inFootnote: Bool

    public init(ref: String, kind: String = "surrounding_context", inFootnote: Bool = false) {
        self.ref = ref
        self.kind = kind
        self.inFootnote = inFootnote
    }
}

/// Output of resolving a Bible reference between two schemes or translation profiles.
public struct Resolution: Equatable, Hashable, Codable, Sendable {
    public let source: String
    public let sourceRef: String
    public let target: String
    public let status: ResolutionStatus
    public let targets: [String]
    public let hops: [Hop]
    public let fallback: Fallback?
    public let note: String?

    public init(
        source: String,
        sourceRef: String,
        target: String,
        status: ResolutionStatus,
        targets: [String],
        hops: [Hop] = [],
        fallback: Fallback? = nil,
        note: String? = nil
    ) {
        self.source = source
        self.sourceRef = sourceRef
        self.target = target
        self.status = status
        self.targets = targets
        self.hops = hops
        self.fallback = fallback
        self.note = note
    }
}

/// Canonical `linkaverse:v1` passage link request (`spec/link-format.md`).
public struct PassageLink: Equatable, Hashable, Codable, Sendable {
    public let version: Int
    public let source: String
    public let sourceRef: String
    public let target: String?

    public init(version: Int = 1, source: String, sourceRef: String, target: String? = nil) {
        self.version = version
        self.source = source
        self.sourceRef = sourceRef
        self.target = target
    }
}
