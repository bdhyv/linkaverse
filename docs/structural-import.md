# Offline structural import

Give the extractor a local directory containing **one edition, one file per book**.
It recursively reads `.usfm`, `.sfm` (UTF-8, optional BOM) and `.usx` (XML),
case-insensitively. It needs only Python's standard library. Keep source files
outside the repository or in its ignored `.cache/` directory.

```sh
mkdir -p .cache
python3 tools/extract_structure.py /path/to/edition > .cache/structure.json &&
python3 tools/swarm/prefilter.py --structure .cache/structure.json
```

An import error exits nonzero without emitting a partial structure. Duplicate
book IDs report both paths, even if the files use different formats. Remove
backup copies from the input tree. Check the exit status before using the
output: shell redirection creates or truncates the destination even on failure.

## What counts

- Primary markers only. USFM ignores the rest of a `\rem` line, and skips
  paired notes, cross-references, figures, alternative labels and sidebars
  across lines. Close those spans explicitly. USX skips corresponding subtrees
  and foreign XML namespaces. The document root must be `usx`.
- USX starts use `code` or `number`. IDs are optional for legacy input.
  If supplied, `sid` and `eid` must match the primary coordinate, for example
  `AAA 2:3-4`. An XML closing tag is not a passage end. A chapter `eid`
  closes the chapter; subsequent verses need a new chapter start.
- Use a three-character uppercase ASCII alphanumeric book ID. Chapters are
  `1`–`9999`, verses `0`–`9999`, without leading zeros. A verse may have one
  lowercase ASCII part letter. Use an ASCII hyphen for a same-chapter bridge.
  The limits bound expansion of numeric input and prevent arbitrary attached
  words from entering bridge labels.
- Distinct parts such as `1a`, `1b-2a`, `2b` are compatible. Repeating a
  coordinate, mixing `1` with `1a`, overlapping bridges, or giving an ambiguous
  range such as `2-2a` fails the import. Disjoint markers need not be in order.

## What the JSON can establish

`maxVerses` stores the largest observed verse per chapter, not a marker count.
Missing slots through the highest chapter, empty chapters and chapters with
only verse zero all have maximum zero. Files without chapters (e.g. front
matter) contribute no counts; an edition with no numbered chapters fails.
`skippedVerses` lists gaps starting at one, after counting the full numeric
extent of each explicit bridge. `bridges` preserves those range labels. A
single subverse counts toward its whole verse; the summary does not assert
that all parts are present.

The extractor cannot infer missing books, trailing chapters or verses,
or correspondence between editions. It is not a full USFM/USX validator.
Use the [verification workflow](swarm-verification.md) before proposing mappings.
