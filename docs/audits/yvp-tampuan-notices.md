# Tampuan 2718: editorial markers are not translated coverage

On 2026-12-24 the Platform metadata and `/v1/bibles/2718/index` agreed
on 52 books, including `EST`, under the same numeric ID, language tag,
title and abbreviation as `yvp-2718-tpu`. Of 261 previously missing
chapters with positive index openings, only ten carried distinct material.
The others carried the same repeated notice. Another 194 previously
nonempty chapters now show only that notice.

## Witness method

This is `tier_0_mechanical` evidence about printed structure and conservative
abstention, **not** a set of new verse correspondences. No chapter was promoted
to the text-verified ledger.

1. Read the full index and compare ordered numeric openings with
   `/v1/bibles/2718/passages/{BOOK}.{CH}?format=html`. Check all 977
   indexed chapters, not just the ones shorter than English. Use
   `tools/yvp/passage_markers.py` to exclude labels and notes and combine
   repeated openings. For the 976 strictly ordered chapters, compare each
   block privately using its alphabetic characters in order (`str.isalpha`,
   no transliteration). Never commit the normalized values.
2. The sole blocks at `1KI 4:1-34`, `JER 1:1-19` and `PSA 3:1-8`
   have the same 40-letter sequence. There were 554 standalone matches
   across the edition: 445 whole chapters, 52 terminal units in partial
   chapters and 57 internal units. Two independent diagnostic readings
   compared nine chapters against ASV 12: `EXO 18`, `DEU 28`, `JDG 2`,
   `1SA 13`, `1KI 2`, `1KI 4`, `PSA 3`, `JER 1`, `ZEC 9`. Both identified
   the eight sampled standalone matches as boilerplate. They did not
   establish semantic correspondence for the neighboring text.
3. Represent notice-only chapters with zero maxima. Trim a terminal notice
   to the preceding printed end, including `2KI 17:17-18` before the notice
   starting at 19. Also trim the punctuation-only `DEU 28:69`. Internal
   notices retain their numbering but block both directions. The mixed
   markers `JDG 2:1-5` and `ZEC 9:1-8` include additional material whose
   role is uncertain: block the ranges without calling them empty.
4. The remaining chapter, `1SA 10`, prints `1` followed by `1-27`. The
   strict parser rejects that overlap. Preserve the original maximum of
   one, guard the entire chapter and do not register a bridge. Withhold
   `1SA 13:15` (potentially partial) and the divergent `HOS 11` and
   `MIC 4–5` boundaries pending evidence.

The updated profile retains all 17 earlier bridges and four mapping rules.
The 79 supported bridges exclude notices. In addition to the effective
tail at `2KI 17`, `2TH 2:16-17` and `HEB 6:19-20` demonstrate why an
index opening is not always the last covered position.

## Replay and limits

The [coordinate receipt](../../data/yvp/marker-exceptions/yvp-2718-tpu.json)
pins both the raw and effective fingerprints. `tools/yvp/marker_exceptions.py`
reverses the printed bridge and notice adjustments to reproduce the raw
table. The gate checks that internal and ambiguous units retain guards.
`index_audit.py` intentionally still shows the raw differences. The
[gap report](../source-gaps.md) distinguishes `noticeOnly` from chapters
absent from the index. A different raw digest disables this classification.
The comparison planner excludes affected chapters as automatic anchors and
routes nonempty affected candidates to manual review.

Fingerprint replay cannot detect wording changes with identical labels.
Recheck the actual edition before renewing these decisions. Same-edition
identity at a valid numbered internal marker means that marker exists;
it does not certify translated material. Cross-edition links to or from
the guarded units abstain.
