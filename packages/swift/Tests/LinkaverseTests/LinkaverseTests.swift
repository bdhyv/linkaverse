import Foundation
import XCTest
@testable import Linkaverse

final class LinkaverseTests: XCTestCase {
    private var repoRoot: URL {
        // packages/swift/Tests/LinkaverseTests/LinkaverseTests.swift -> repo root is 4 levels up
        URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
            .deletingLastPathComponent()
    }

    private func runConformance(engine: LinkaverseEngine, compare: LinkaverseEngine? = nil) throws -> Int {
        let suiteDir = repoRoot.appendingPathComponent("conformance/v1")
        let files = try FileManager.default.contentsOfDirectory(at: suiteDir, includingPropertiesForKeys: nil)
            .filter { $0.pathExtension == "json" }
            .sorted { $0.lastPathComponent < $1.lastPathComponent }

        var count = 0
        for file in files {
            let suite = try parseJSON(try Data(contentsOf: file))
            for c in try suite.get("cases").array("cases") {
                let id = try c.get("id").text("id")
                let srcRef = try c.get("sourceRef").text("sourceRef")
                let src = try c.get("source").text("source")
                let dst = try c.get("target").text("target")
                let exp = try c.get("expected")

                let res = try engine.resolve(srcRef, from: src, to: dst)
                XCTAssertEqual(res.status.rawValue, try exp.get("status").text("status"), "status mismatch: \(id)")
                let expectedTargets = try exp.get("targets").array("targets").map { try $0.text("target") }
                XCTAssertEqual(res.targets, expectedTargets, "targets mismatch: \(id)")

                if let refVal = try exp.object()["fallbackRef"] {
                    if case .null = refVal {
                        XCTAssertNil(res.fallback, "expected nil fallback: \(id)")
                    } else {
                        XCTAssertEqual(res.fallback?.ref, try refVal.text("fallbackRef"), "fallbackRef mismatch: \(id)")
                    }
                }
                if let fb = try exp.opt("fallback") {
                    XCTAssertNotNil(res.fallback, "missing fallback: \(id)")
                    XCTAssertEqual(res.fallback?.ref, try fb.get("ref").text("fallback.ref"), "fallback.ref mismatch: \(id)")
                    if let fn = try fb.opt("inFootnote") {
                        XCTAssertEqual(res.fallback?.inFootnote, try fn.boolean("inFootnote"), "fallback.inFootnote mismatch: \(id)")
                    }
                }
                if let other = compare {
                    let refRes = try other.resolve(srcRef, from: src, to: dst)
                    XCTAssertEqual(res.status, refRes.status, "v2 parity status: \(id)")
                    XCTAssertEqual(res.targets, refRes.targets, "v2 parity targets: \(id)")
                    XCTAssertEqual(res.fallback, refRes.fallback, "v2 parity fallback: \(id)")
                    XCTAssertEqual(res.hops, refRes.hops, "v2 parity hops: \(id)")
                }
                count += 1
            }
        }
        XCTAssertGreaterThan(count, 500)
        return count
    }

    func testEntireV1ConformanceSuite() throws {
        let bundleURL = repoRoot.appendingPathComponent("web/bundle.json")
        let engine = try LinkaverseEngine(bundleData: try Data(contentsOf: bundleURL))
        let count = try runConformance(engine: engine)
        print("Swift v1 conformance passed: \(count) vectors across \(engine.availableIds().count) catalog IDs")
    }

    private struct CatalogProbes: Decodable {
        let aliases: [String: String]
        let cases: [Resolution]
    }

    private func checkCatalog(_ engines: [LinkaverseEngine]) throws {
        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        proc.arguments = ["python3", repoRoot.appendingPathComponent("tools/sdk_probes.py").path]
        let output = Pipe()
        proc.standardOutput = output
        try proc.run()
        let data = output.fileHandleForReading.readDataToEndOfFile()
        proc.waitUntilExit()
        XCTAssertEqual(proc.terminationStatus, 0)
        let probes = try JSONDecoder().decode(CatalogProbes.self, from: data)
        XCTAssertFalse(probes.cases.isEmpty)
        for engine in engines {
            for (id, profile) in probes.aliases {
                let numeric = try XCTUnwrap(Int(id))
                XCTAssertEqual(engine.profileId(forYouVersionId: numeric), profile)
            }
            for expected in probes.cases {
                let r = try engine.resolve(expected.sourceRef, from: expected.source, to: expected.target)
                // Explanatory notes are deliberately absent in compact bundles.
                let actual = Resolution(source: r.source, sourceRef: r.sourceRef, target: r.target,
                                        status: r.status, targets: r.targets, hops: r.hops, fallback: r.fallback)
                XCTAssertEqual(actual, expected)
            }
        }
        print("Swift catalog parity: \(probes.cases.count) probes, \(probes.aliases.count) numeric IDs")
    }

    func testEntireV2CompactConformanceSuite() throws {
        let tmp = FileManager.default.temporaryDirectory
            .appendingPathComponent("linkaverse-swift-compact-\(ProcessInfo.processInfo.processIdentifier).json")
        defer { try? FileManager.default.removeItem(at: tmp) }

        let proc = Process()
        proc.executableURL = URL(fileURLWithPath: "/usr/bin/env")
        proc.arguments = [
            "python3",
            repoRoot.appendingPathComponent("tools/build_bundle.py").path,
            "--compact",
            "--out",
            tmp.path
        ]
        try proc.run()
        proc.waitUntilExit()
        XCTAssertEqual(proc.terminationStatus, 0, "tools/build_bundle.py --compact failed")

        let compactData = try Data(contentsOf: tmp)
        let fullData = try Data(contentsOf: repoRoot.appendingPathComponent("web/bundle.json"))
        let full = try LinkaverseEngine(bundleData: fullData)
        let compact = try LinkaverseEngine(bundleData: compactData)

        XCTAssertEqual(compact.availableIds(), full.availableIds())
        for eng in [full, compact] {
            XCTAssertEqual(eng.profileId(forYouVersionId: 59), "yvp-59-esv")
            XCTAssertEqual(eng.profileId(forYouVersionId: 116), "yvp-116-nlt")
            XCTAssertEqual(eng.profileId(forYouVersionId: 111), "yvp-111-niv11")
            XCTAssertEqual(eng.profileId(forYouVersionId: 93), "yvp-93-lsg")
            XCTAssertEqual(eng.profileId(forYouVersionId: 3034), "yvp-3034-bsb")
            XCTAssertNil(eng.profileId(forYouVersionId: 0))
            XCTAssertNil(eng.profileId(forYouVersionId: -1))
            XCTAssertNil(eng.profileId(forYouVersionId: 999999))

            let rev = try eng.resolve("REV 12:17", fromYouVersion: 59, toYouVersion: 116)
            XCTAssertEqual(rev.status, .split)
            XCTAssertEqual(rev.targets, ["REV 12:17-18"])

            let mat = try eng.resolve("MAT 12:47", fromYouVersion: 116, toYouVersion: 59)
            XCTAssertEqual(mat.status, .absentTextualVariant)
            XCTAssertTrue(mat.targets.isEmpty)
            XCTAssertEqual(mat.fallback?.ref, "MAT 12:46-48")
            XCTAssertEqual(mat.fallback?.inFootnote, true)

            let num = try eng.resolve("NUM 1:20", fromYouVersion: 59, toYouVersion: 116)
            XCTAssertEqual(num.status, .merged)
            XCTAssertEqual(num.targets, ["NUM 1:20-21"])

            XCTAssertThrowsError(try eng.resolve("JHN 3:16", fromYouVersion: 999999, toYouVersion: 116))
            XCTAssertThrowsError(try eng.resolve("JHN 3:16", fromYouVersion: 59, toYouVersion: 0))
        }
        let count = try runConformance(engine: compact, compare: full)
        try checkCatalog([full, compact])
        print("Swift v2 compact conformance passed: \(count) vectors with exact v1 parity (\(compactData.count) bytes)")
    }

    func testPassageLinkCodecSpec() throws {
        let withTarget = PassageLink(source: "kjv-1769", sourceRef: "MAT 18:11", target: "niv-2011")
        let uri = try withTarget.formatURI()
        XCTAssertEqual(uri, "linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011")
        XCTAssertEqual(try PassageLink.parseURI(uri), withTarget)
        XCTAssertEqual(try PassageLink.parseURI("LINKAVERSE:v1/kjv-1769/MAT%2018%3A11?target=niv-2011"), withTarget)

        let withoutTarget = PassageLink(source: "org", sourceRef: "GEN 31:55-32:2")
        let uri2 = try withoutTarget.formatURI()
        XCTAssertEqual(uri2, "linkaverse:v1/org/GEN%2031%3A55-32%3A2")
        XCTAssertEqual(try PassageLink.parseURI(uri2), withoutTarget)

        let json = #"{"version":1,"source":"kjv-1769","sourceRef":"PSA 51:0","target":"eng"}"#.data(using: .utf8)!
        XCTAssertEqual(
            try PassageLink.parseJSONObject(json),
            PassageLink(source: "kjv-1769", sourceRef: "PSA 51:0", target: "eng")
        )

        for badURI in [
            "",
            "http:v1/eng/JHN%203%3A16",
            "linkaverse://host/v1/eng/JHN%203%3A16",
            "linkaverse:v2/eng/JHN%203%3A16",
            "linkaverse:v1/eng/JHN%203%3A16#frag",
            "linkaverse:v1/eng/JHN%203%3A16?",
            "linkaverse:v1/eng/JHN%203%3A16?target=",
            "linkaverse:v1/eng/JHN%203%3A16?target=org&target=vul",
            "linkaverse:v1/eng/JHN%203%3A16?foo=bar",
            "linkaverse:v1/eng/JHN%203%3A16%ZZ",
            "linkaverse:v1/ENG/JHN%203%3A16",
            "linkaverse:v1/eng/GEN%201%3A1-1%3A2"
        ] {
            XCTAssertThrowsError(try PassageLink.parseURI(badURI), "should reject: \(badURI)")
        }

        for badJSON in [
            #"{"version":2,"source":"eng","sourceRef":"JHN 3:16"}"#,
            #"{"version":true,"source":"eng","sourceRef":"JHN 3:16"}"#,
            #"{"version":1,"source":"eng","sourceRef":"JHN 3:16","target":null}"#,
            #"{"version":1,"source":"eng","sourceRef":"JHN 3:16","target":""}"#,
            #"{"version":1,"source":"eng","sourceRef":"JHN 3:16","extra":1}"#
        ] {
            XCTAssertThrowsError(
                try PassageLink.parseJSONObject(badJSON.data(using: .utf8)!),
                "should reject JSON: \(badJSON)"
            )
        }
    }

    func testValidationCompactV2AndErrors() throws {
        let compact = """
        {
          "bundleVersion": "2.0.0",
          "tables": {
            "chapters": [[36, 52, 56], [36, 52, 56]],
            "rules": [
              ["EZA", 1, 1, 36, 2, 0, "cross_book", "2ES"],
              ["PSA", 2, 1, 5, -1, 1, "parallel_range"],
              ["GEN 1:1", "GEN 1:1a", "partial"]
            ],
            "canons": [
              {"type": "custom", "books": ["EZA"]},
              {"type": "custom", "books": ["2ES", "PSA", "GEN"]}
            ],
            "overrides": [[1, 36]],
            "mvo": [{"EZA": 0}],
            "bridgeRefs": ["EZA 1:1-2"],
            "br": [[0]],
            "om": [[{"ref": "2ES 3:36", "reason": "textual_variant", "fallbackAnchor": "2ES 3:35", "inFootnote": true}]],
            "mo": [[0]],
            "um": [["GEN 1:2"]]
          },
          "schemes": {
            "org": {"name": "Original", "basedOn": null, "maxVerses": {"2ES": 0, "PSA": 0, "GEN": 0}, "mappings": []},
            "eth": {"name": "Ethiopic", "basedOn": "org", "maxVerses": {"EZA": 1, "GEN": 1, "PSA": 1}, "mappings": [0], "um": ["GEN 2", ["PSA 3", "parent"]]}
          },
          "profiles": {
            "p_eth": {"base": "eth", "abbr": "ETH", "lang": "amh", "canon": 0, "mvo": 0, "br": 0},
            "p_org": {"base": "org", "abbr": "ORG", "lang": "eng", "canon": 1, "om": 0, "um": 0}
          }
        }
        """
        let engine = try LinkaverseEngine(bundleString: compact)
        let r = try engine.resolve("EZA 1:1", from: "p_eth", to: "p_org")
        XCTAssertEqual(r.status, .renumbered)
        XCTAssertEqual(r.targets, ["2ES 3:1"])
        XCTAssertEqual(r.hops.count, 3)

        let br = try engine.resolve("2ES 3:1", from: "p_org", to: "p_eth")
        XCTAssertEqual(br.status, .merged)
        XCTAssertEqual(br.targets, ["EZA 1:1-2"])

        let om = try engine.resolve("EZA 1:36", from: "p_eth", to: "p_org")
        XCTAssertEqual(om.status, .absentTextualVariant)
        XCTAssertEqual(om.fallback?.ref, "2ES 3:35")
        XCTAssertEqual(om.fallback?.inFootnote, true)

        XCTAssertEqual(try engine.resolve("GEN 1:2", from: "org", to: "p_org").status, .unmapped)
        XCTAssertEqual(try engine.resolve("GEN 2:1", from: "eth", to: "org").status, .unmapped)
        XCTAssertEqual(try engine.resolve("PSA 3:1", from: "org", to: "eth").status, .unmapped)

        XCTAssertThrowsError(try engine.resolve("EZA 1:5-1", from: "p_eth", to: "p_org"))
        XCTAssertThrowsError(try engine.resolve("EZA 1:1", from: "missing", to: "p_org"))
        XCTAssertThrowsError(try LinkaverseEngine(bundleString: compact.replacingOccurrences(of: "2.0.0", with: "3.0.0")))
        XCTAssertThrowsError(try LinkaverseEngine(bundleString: compact.replacingOccurrences(of: "\"canon\": 0", with: "\"canon\": 99")))
        XCTAssertThrowsError(try LinkaverseEngine(bundleString: compact.replacingOccurrences(of: "[[1, 36]]", with: "[[1, 36, 2]]")))
        XCTAssertThrowsError(try LinkaverseEngine(bundleString: compact.replacingOccurrences(of: "\"basedOn\": null", with: "\"basedOn\": \"org\"")))

        // Compact v2 explicit ext: null suppresses yvp-<id>- inference, while omitted ext infers it
        let withYvp = compact.replacingOccurrences(
            of: "\"p_eth\": {\"base\": \"eth\", \"abbr\": \"ETH\", \"lang\": \"amh\", \"canon\": 0, \"mvo\": 0, \"br\": 0},",
            with: "\"yvp-777-eth\": {\"base\": \"eth\", \"abbr\": \"ETH\", \"lang\": \"amh\", \"canon\": 0, \"mvo\": 0, \"br\": 0},\n            \"yvp-888-null\": {\"base\": \"eth\", \"abbr\": \"NUL\", \"lang\": \"amh\", \"canon\": 0, \"ext\": null},"
        )
        let yvpEngine = try LinkaverseEngine(bundleString: withYvp)
        XCTAssertEqual(yvpEngine.profileId(forYouVersionId: 777), "yvp-777-eth")
        XCTAssertNil(yvpEngine.profileId(forYouVersionId: 888))
    }
}
