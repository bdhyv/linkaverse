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

## From an import to a reviewable draft

Run the sniffer on the complete observed edition before selecting a base:

```sh
python3 tools/sniff.py --structure .cache/structure.json --report
```

The report ranks schemes by observed chapter differences and missing books.
`confidenceScore` is the selected scheme's fraction of matching chapter maxima,
not a probability of correct verse alignment. On a tie, `baseScheme` previews
the first candidate for diagnostics. `bestSchemes` lists **all** tied schemes,
even if there are more than five. When `requiresBaseChoice` is true, use edition
documentation to choose a base explicitly or stop at the report. Matching
fingerprints do not authorize copying another edition's decisions.

For example, **only if `eng` was independently established**:

```sh
python3 tools/swarm/run_pilot.py --structure .cache/structure.json \
  --id example-edition --abbreviation EX --language en --base-scheme eng \
  --profile-out .cache/example-edition.json --report-out .cache/example-review.json
```

Both `sniff.py` and the full-edition pilot require an explicit `--base-scheme`
to emit a tied draft. Local JSON imports accept only the three extractor fields.
Invalid counts, duplicate keys, overlapping markers and gaps inside a bridge
stop processing. Subverse bridges remain visible in the report but cannot be
silently rounded into the registry's numeric bridge format.

The draft guards flagged chapters with `unmapped`. A skipped marker by itself
does not establish a textual variant, footnote or safe fallback. Retain the
report for the list of gaps and complete the [chapter reviews](swarm-verification.md#applying-chapter-proposals-to-a-draft).
Review the canon, including any partial books. Before proposing a profile,
attach structural provenance, add independent conformance cases and follow
the [contribution checks](../CONTRIBUTING.md). Never publish a working cache,
unedited draft, worker response or source file.
