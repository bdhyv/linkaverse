# Contributing to Linkaverse

Human contributors and AI coding/verification agents follow the same workflow and the same automated gatekeeper.

## Getting started (humans)

1. Read `README.md`, `docs/architecture.md`, and `work/OPEN_TASKS.md`.
2. Pick one atomic task from `work/OPEN_TASKS.md` (or open an issue describing a new one).
3. Make focused changes in the sharded paths (`data/patches/<scheme>/`, `registry/profiles/<id>.json`, `conformance/v1/<topic>.json`, `packages/<lang>/`, `tools/`).
4. If you edited `data/patches/`, recompile canonical schemes:
   ```bash
   python3 tools/compile_schemes.py
   ```
5. Run the gatekeeper before committing or opening a PR:
   ```bash
   python3 tools/validate_repo.py
   ```

## Structural contracts

The offline gate parses source JSON strictly, including new files before staging.
It applies the [published schemas](spec/schemas/) to profiles, schemes, patches,
disputes and conformance suites. Tests also check the Python resolver's serialized
output for each vector. `tools/schema_checks.py` implements just the repository's
schema vocabulary, not general Draft 2020-12. It rejects unsupported keywords and
unregistered references, treats `format` as an annotation, and requires integer
syntax for integers. Patch rules reuse the scheme definitions locally.

Use unique case IDs across all suites. `expected.fallbackRef` checks a reference
only; explicit `null` asserts that no fallback exists. To check the footnote flag
too, use `expected.fallback` with `ref` and `inFootnote` (including `false`).
If both assertions appear, they must agree. `fallbackAnchor` belongs to profile
omissions, not conformance expectations.

## Reproducing a scheme build

`python3 tools/compile_schemes.py --check` downloads any missing Copenhagen
inputs into `.cache/copenhagen-alliance/`, verifies their exact bytes, replays
the patches and compares every output with the committed files. CI runs this
separately from the offline gate. Add `--offline` to forbid downloads; the
same flag works for `tools/audit_upstream.py` and `tools/audit_tvtms.py`.
The latter also needs `.cache/stepbible/tvtms.txt`. An unexpected checksum
stops the build without overwriting the local input. Use a fresh `--cache-dir`
to compare with a clean download.

Patches run in filename order. `remove` must name an active source rule.
Replace a rule by removing it explicitly and adding its replacement, either
in the same patch or a later one. If a new upstream release is intentional,
review its structural changes, update the revision and digests together in
`tools/copenhagen.py` or `tools/audit_tvtms.py`, reproduce both audits, and
reconcile affected patches before rebuilding. Never commit the cache.

## Profile coordinates

The gate checks mapping sources against the edition's canon and effective
chapter counts, and mapping targets against its base scheme. Use `renumber`
for the stored relation; `renumbered` is a result status. A range cannot
cross an absent chapter, lose a subverse endpoint, or overlap another rule
on either side. Distinct subverses may have separate rules. Use a single
explicit split or merge for a one-to-many or many-to-one correspondence.

Omissions use one canonical edition coordinate per entry. A fallback anchor
must also fit the edition. A verse cannot be both omitted and printed in a
bridge or claimed by a mapping source. For discrepancies between an edition's
recorded and reconstructed chapter counts, follow the
[index audit](docs/audits/yvp-index-reconciliation.md).

## Getting started (AI agents)

Read `AGENTS.md` first, pick one task from `work/OPEN_TASKS.md`, follow the copyright and provenance rules in `AGENTS.md`, and run `python3 tools/validate_repo.py` before committing.

## Data and copyright rule

Never commit Scripture text anywhere in this repository (including tests, fixtures, comments, or commit messages). Translation profiles and patches store structural coordinates, verse counts, relation kinds, and scholarly notes only.

Comparing transient blocks of verses between YouVersion Platform Bibles with LLMs (stored locally under `.cache/`, never committed) to verify or derive structural versification mappings is permitted; training models, scraping/redistributing text, or generating end-user commentary is not.
