# Linkaverse passage links, version 1

A passage link records the coordinate system in which a reference was written. A reader may resolve the same link into several target editions without losing the original reference. A link contains structural coordinates only.

## URI and JSON representations

The following two forms encode the same request.

```text
linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011
```

```json
{
  "version": 1,
  "source": "kjv-1769",
  "sourceRef": "MAT 18:11",
  "target": "niv-2011"
}
```

| JSON field | URI location | Meaning |
| --- | --- | --- |
| `version` | Literal `v1` | Required integer, currently 1. |
| `source` | First segment after `v1/` | Required registered scheme or translation profile ID. |
| `sourceRef` | Next segment | Required single normalized span in the source coordinate system. |
| `target` | Optional `target` query parameter | Preferred destination scheme or profile ID. Omit to use the reader's active edition, or the source if no edition is selected. |

The canonical URI has the form `linkaverse:v1/<source>/<sourceRef>[?target=<target>]`. There is no authority or fragment. Encode each component separately with UTF-8 and RFC 3986 percent-encoding, leaving only unreserved characters literal and using uppercase hexadecimal. A space encodes as `%20`. Split the URI into components before decoding each value once. Accept URI scheme names case-insensitively. Treat IDs and book codes as case-sensitive. [RFC 3986, sections 2 and 3](https://www.rfc-editor.org/rfc/rfc3986)

IDs are nonempty ASCII strings matching `[a-z0-9][a-z0-9_-]*`. A source reference consists of an uppercase three-character USFM book code (digits allowed), a space, and a span. Chapter numbers start at 1. Verse numbers start at 0 to accommodate numbered superscriptions. Use decimal integers without leading zeroes, optional lowercase verse parts, and inclusive endpoints in source order. Omit the end for a point and omit the second chapter for a same-chapter range. Each link addresses one book. Examples are `PSA 51:0`, `REV 13:1a`, `MAL 4:1-6`, and `GEN 31:55-32:2`.

A v1 parser rejects malformed percent escapes, invalid component values, repeated fields, unknown fields or parameters, and unsupported versions. An empty or null target is invalid. An unknown registry ID is syntactically valid but requires a compatible registry to resolve. Preserve the original request in that case. URI and JSON round trips must preserve all field values, including an omitted target.

## Opening a link

1. Decode the request, select the target, and look up both IDs in the local registry. A scheme identifies a coordinate system. A reader needs an actual edition to display Scripture.
2. Validate the source span against available edition data and resolve the **whole span**. Retain the source coordinates when switching editions or sharing the original link.
3. Handle the resolver's status using the table below. Preserve target order and the full scope of each returned span. The result is a separate object with its own [resolution result schema](schemas/resolution-result.schema.json).

| Result | Reader behavior |
| --- | --- |
| `exact`, `renumbered` | Open the returned target spans. Display their target-edition references. |
| `split`, `merged`, `partial` | Keep all returned spans, including bridges and verse-part suffixes. If the reader can highlight only whole verses, label the display as a wider selection and preserve the precise result. |
| `absent_textual_variant`, `absent_canon`, `unmapped` | Explain the status. If a resolver-supplied fallback exists, offer it as nearby context in the target edition. Otherwise offer the original reference or an edition selector. |

For the example above, the v1 conformance suite expects `absent_textual_variant`, an empty target list, and `MAT 18:10-12` as neighboring context. Opening that context must preserve the omission status. For `linkaverse:v1/vul/TOB%201%3A1?target=niv-2011`, the expected result is `absent_canon` with no fallback. If a target is unavailable locally, keep it in the request and let the reader choose another edition. [Conformance vectors](../conformance/v1/canonical-edge-cases.json)

### Honest abstention (`unmapped`) and coordinate bounds

Returning `status: "unmapped"` with an empty target list is an intentional, authoritative resolution outcome rather than an engine error. Resolvers return `unmapped` when:

- The source book is outside the source canon, either endpoint exceeds the source table, or any chapter in the input span is missing or has zero numbered verses. Reject the whole span before expansion, even for same-edition requests. This differs from a valid source whose **target** lacks the book (`absent_canon`).
- A scheme or profile declares an explicit `unmapped` abstention for a book, chapter, or span (for example, distinct ancient textual recensions or an unverified structural delta) and no more-specific explicit mapping rule applies.
- All resolved coordinates fall outside the target edition's chapter bounds and are not covered by an explicit target verse bridge. When only some target coordinates are lost, return `partial` with the surviving spans.

Readers should treat `unmapped` honestly: surface the original reference and offer an edition selector or chapter-level navigation instead of jumping to a fabricated verse coordinate. See [Honest Abstention Policy](../docs/abstention-policy.md).
