package org.linkaverse

/** Error thrown when loading a bundle, parsing a reference or link, or resolving a reference. */
class LinkaverseException(message: String) : IllegalArgumentException(message)

/** Resolution status returned by [LinkaverseEngine.resolve]. */
enum class ResolutionStatus(val wireValue: String) {
    EXACT("exact"),
    RENUMBERED("renumbered"),
    PARTIAL("partial"),
    SPLIT("split"),
    MERGED("merged"),
    UNMAPPED("unmapped"),
    ABSENT_CANON("absent_canon"),
    ABSENT_TEXTUAL_VARIANT("absent_textual_variant");
}

/** Single step along the ancestry path between source and target nodes. */
data class Hop(
    val from: String,
    val to: String,
    val ref: String,
)

/** Neighboring context anchor offered when a verse is omitted in the target translation. */
data class Fallback(
    val ref: String,
    val kind: String = "surrounding_context",
    val inFootnote: Boolean = false,
)

/** Output of resolving a Bible reference between two schemes or translation profiles. */
data class Resolution(
    val source: String,
    val sourceRef: String,
    val target: String,
    val status: ResolutionStatus,
    val targets: List<String>,
    val hops: List<Hop> = emptyList(),
    val fallback: Fallback? = null,
    val note: String? = null,
)

/** Canonical `linkaverse:v1` passage link request (`spec/link-format.md`). */
data class PassageLink(
    val version: Int = 1,
    val source: String,
    val sourceRef: String,
    val target: String? = null,
)
