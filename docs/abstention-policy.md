# Honest Abstention Policy

**Core principle:** *Sometimes "no mapping" is better than a bad mapping.*

Linkaverse prefers returning `status: "unmapped"` with an empty `targets` list over silently fabricating an identity pass-through, guessing across unverified chapter-count deltas, or forcing verse-for-verse mappings onto genuinely divergent ancient literary recensions.

## Three layers of honest abstention

### 1. Source and target bounds (automatic across all six runtimes)

Before expanding a range or returning a same-edition result, check the source
canon, both endpoint coordinates and every intervening chapter. A book outside
the source canon, a missing or zero-count chapter, or a verse above the source
maximum invalidates the **whole input**. Return `unmapped`, no targets, no
fallback and no hops. Do not silently shorten the selection. Verse `0` is
allowed only in an existing, positive-count chapter. This is a structural
check; it does not infer content, subverse labels or textual omissions.

For example, `yvp-1005-apeant` has 19 positions in `1TH 2`. Its `1TH 2:20-3:1`
cannot resolve as just `1TH 3:1`. In the opposite direction, `eng 1TH 2:19-20`
is a valid input and the edition can return `partial` with `1TH 2:19`.
See [source-bound conformance cases](../conformance/v1/source-bounds.json).

After traversing the scheme/profile ancestry graph and applying target canon, `omissions`, and explicit `bridges`, every runtime checks every remaining target verse coordinate against the target node's effective `maxVerses` (base scheme merged with `maxVerseOverrides`):

- A verse covered by an explicit target `bridge` is always preserved (even when a catalog index only records the bridge's opening verse in `maxVerseOverrides`).
- An un-bridged verse whose target chapter is absent, untranslated (`max == 0`), or shorter than the resolved verse number is dropped rather than returned as `exact` or `renumbered`.
- If all points are dropped, the resolver returns `status: "unmapped"` with `targets: []`. If some points survive, it returns `status: "partial"` with only the valid target spans.
- Verse `0` (Psalm superscriptions such as `PSA 51:0`) remains valid whenever the target chapter has `max > 0`.

### 2. Explicit `unmapped` declarations (schemes and translation profiles)
Both canonical schemes (`spec/schemas/versification-scheme.schema.json`) and translation profiles (`spec/schemas/translation-profile.schema.json`) support an optional `unmapped` array:

```json
{
  "ref": "EXO 37",
  "side": "both",
  "reason": "recension_divergence",
  "note": "Old Greek Tabernacle re-edition diverges structurally from MT Exodus 37."
}
```

- **Granularity of `ref`:** whole book (`"JDT"`), whole chapter (`"EXO 37"`), or specific verse/span (`"EXO 36:1-8"`).
- **Edge direction (`side`):**
  - `"both"` (default): applies on both upward (`child -> parent`) and downward (`parent -> child`) hops.
  - `"source"`: applies only on the upward hop (useful when chapter numbers shift between child and parent, such as `ethiopian_custom PSA 71` vs `org PSA 72`).
  - `"parent"`: applies only on the downward hop (e.g. `org PSA 72` resolving into `ethiopian_custom`).
- **Rule precedence:** Explicit `mappings` / `mappingOverrides` ALWAYS take precedence over `unmapped`. This lets a scheme declare an entire divergent chapter as `unmapped` while still resolving the specific verses inside that chapter that do have verified correspondences.
- **Canon precedence:** If an upward hop drops points solely due to `unmapped` and none of the dropped books exist in the target's canon (for example `vul -> niv-2011 TOB 1:1`), the resolver still returns `absent_canon` rather than `unmapped`.
- **Allowed reasons:**
  - `recension_divergence`: distinct ancient literary editions with non-isomorphic verse structure (e.g. Jerome's Aramaic-based Vulgate Judith/Tobit, Sirach GII/transpositions, Old Greek Exodus 36-39, 1 Kings 7).
  - `unverified_structural_delta`: chapter-count mismatch where no open-licensed primary witness has yet been inspected to verify the exact verse boundary.
  - `editorial_reordering`: an edition rearranges pericopes or additions across chapters without a verified verse-by-verse table.

### 3. Scholarly dispute and swarm adjudication abstention
- `spec/dispute-policy.json` records `abstentionPolicy` as an authoritative ruling option alongside concrete mapping rules.
- `spec/schemas/dispute.schema.json` includes the `recension_divergence` category.
- `tools/swarm/adjudicate.py` accepts `"unmapped"` (with empty `targets`) as a valid worker kind so two independent verification workers can consensually abstain rather than hallucinate a correspondence.
- Every abstention remains **upgradable by evidence**: whenever a human scholar or verified alignment corpus supplies witness-backed rules for an `unmapped` region, explicit mapping rules or a follow-up patch can replace the abstention without breaking consumers.
