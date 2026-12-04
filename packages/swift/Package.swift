// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "Linkaverse",
    platforms: [
        .macOS(.v13),
        .iOS(.v15),
        .tvOS(.v15),
        .watchOS(.v8)
    ],
    products: [
        .library(name: "Linkaverse", targets: ["Linkaverse"])
    ],
    targets: [
        .target(name: "Linkaverse"),
        .testTarget(name: "LinkaverseTests", dependencies: ["Linkaverse"])
    ]
)
