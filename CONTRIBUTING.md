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

## Getting started (AI agents)

Read `AGENTS.md` first, pick one task from `work/OPEN_TASKS.md`, follow the copyright and provenance rules in `AGENTS.md`, and run `python3 tools/validate_repo.py` before committing.

## Data and copyright rule

Never commit Scripture text anywhere in this repository (including tests, fixtures, comments, or commit messages). Translation profiles and patches store structural coordinates, verse counts, relation kinds, and scholarly notes only.

Comparing transient blocks of verses between YouVersion Platform Bibles with LLMs (stored locally under `.cache/`, never committed) to verify or derive structural versification mappings is permitted; training models, scraping/redistributing text, or generating end-user commentary is not.
