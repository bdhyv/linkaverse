# Swarm verification architecture

This document defines how Linkaverse uses coordinated LLM agents to verify and discover verse-to-verse mappings across Bible translations without hallucination, copyright violations, or merge chaos.

## Why swarming works here, and where naive swarming fails

Historical versification tables went unvalidated for decades because manual review does not scale. There are roughly 31,102 verses per Bible, around 40 documented historical traditions, and over a thousand open-licensed translations in hundreds of languages.

Comparing two actual verses of text side-by-side to determine whether verse `X` in Translation A covers the same clauses as verse `Y` in Anchor B is a cross-lingual semantic alignment task that modern LLMs perform accurately.

Naive brute-force swarming still fails in four predictable ways:

1. **Wasted work.** Over 90% of chapters in most Bibles have identical verse counts and zero known divergence history. Running LLMs over all 31,102 verses per translation burns tokens on trivial chapters.
2. **Hallucination from memory.** Asking an LLM "what is Psalm 51:1 in Russian Synodal?" without supplying the texts produces plausible wrong answers.
3. **Copyright exposure.** Sending copyrighted Bible texts to external LLM APIs violates publisher agreements.
4. **Silent corruption.** A single unverified model run can drop a verse, invent a verse number, or misclassify a subtle clause split.

Linkaverse solves all four with a **deterministic-filter, text-grounded, dual-consensus** pipeline.

## Pipeline overview

```
Open-licensed Bible (USFM / USX / plain verse table)
    |
    v
[1. Deterministic Pre-Filter]  (zero LLM cost)
    - Compare chapter maxVerses against org, eng, lxx, vul, rso, rsc
    - Identify verse bridges (\v 1-2), skipped verse numbers, and verse 0 titles
    - Flag chapters where counts differ OR chapter is in the ~150 known divergence zones
    |
    +--> Clean chapters (~85-95%): accept via mechanical structure match (tier_0_mechanical)
    |
    v
[2. Text-Grounded Swarm Workers]  (only flagged chapters, ~50-200 chapters per Bible)
    - Input: full chapter text of Target + full chapter text of Anchor (org/BHS/SBLGNT or aligned gateway text)
    - Worker A (Model Family 1) produces structured alignment JSON with text-boundary quotes
    - Worker B (Model Family 2, blind to A) produces structured alignment JSON independently
    |
    v
[3. Deterministic Adjudicator]  (zero LLM cost)
    - Verify schema, bounds, full chapter coverage (no dropped verses), monotonicity checks
    - Compare Worker A vs Worker B vs upstream .vrs / TVTMS
    |
    +--> Full agreement + invariants pass --> emit verified mapping (tier_1_llm_verified)
    |
    v
[4. Escalation / Dispute Queue]
    - Disagreements (sub-verse splits, LXX Jeremiah reorderings, dynamic-equivalence bridges)
    - Run Judge Agent with original-language lexical evidence (Macula / TAHOT / BSB tables)
    - If still unresolved, write atomic dispute file to data/disputes/ for human scholarly review
```

## Step 1: Deterministic pre-filter

For a local edition, extract the primary book, chapter and verse markers, then pass the resulting JSON to the pre-filter. Keep one edition per input directory. The extractor writes only chapter maxima, gaps in the observed numbering, and explicit verse bridges.

```bash
mkdir -p .cache
python3 tools/extract_structure.py /path/to/edition > .cache/structure.json
python3 tools/swarm/prefilter.py --structure .cache/structure.json
```

The extractor reads USFM markers and USX start milestones. It ignores alternate and published verse labels and cannot infer missing verses after a chapter's final marker. [USFM and USX marker syntax](https://docs.usfm.bible/usfm/3.1.1/syntax.html)

Before calling any LLM, a deterministic script inspects the target Bible's structure:

- **Exact-match fast path.** If a chapter's verse count matches the candidate base scheme, has no bridged or missing verse numbers, and is not in the known divergence zone list (chapters where two traditions have the *same* verse count but shifted internal boundaries, such as certain Psalms or Exodus 20 / Deuteronomy 5), mark it `tier_0_mechanical` without LLM calls.
- **Flagged chapters.** Queue a chapter for swarm verification if any of the following hold:
  - Its max verse count differs from `org` or its candidate base scheme.
  - It contains skipped verse numbers (potential critical-text omissions) or bridged markers (`\v 1-2`).
  - It falls in the curated list of ~150 historically divergent chapters (Psalms 3-147, Exodus 8/20/22/36-39, Lev 5-6, Num 16-17/25/29-30, Deut 5/12/22-23/28-29, 1 Sam 20-21/23-24, 1 Kgs 4-5/22, 2 Kgs 11-12, 1 Chr 5-6/12, 2 Chr 1-2/13-14, Neh 3-4/7/9-10, Job 40-41, Isa 8-9/63-64, Jer 8-9/25-51, Ezek 20-21, Dan 3-6, Hos 1-2/11-14, Joel 2-4, Jon 1-2, Mic 4-5, Nah 1-2, Zech 1-2, Mal 3-4, 2 Cor 13, 3 John 1, Rev 12-13, the 16 NT critical-text verses, and Deuterocanon).

For a typical 66-book Bible, this shrinks verification from 1,189 chapters (~31,102 verses) to roughly 100 to 200 chapters (~2,500 to 4,500 verses). At current API pricing, dual-model verification of an entire translation costs a few dollars or less.

## Step 2: Text-grounded worker contract

Every worker receives **only** the chapter text from the target open-licensed translation and the corresponding anchor text (plus adjacent boundary chapters when a chapter boundary shift is possible, such as Malachi 3-4 or Joel 2-4).

Workers must:
1. Map every printed unit in the target chapter to its counterpart(s) in the anchor (`exact`, `renumbered`, `split`, `merged`, `partial`, `absent_textual_variant`, `absent_canon`), or use `unmapped` with empty targets when evidence is insufficient.
2. Cite the opening and closing anchor words (short non-redistributed snippet used only in local verification logs, never committed to the repo) that justify any non-1:1 boundary.
3. Explicitly report any verse present in one text and missing from the other, rather than stretching an adjacent verse to hide the gap.

## Step 3: Deterministic adjudicator

A Python validator checks every worker output before anything enters `data/` or `registry/`:

- **Coverage invariant.** Every verse number present in the target chapter appears on the source side of the alignment; every verse number in the anchor chapter is either mapped or explicitly classified as omitted/moved to an adjacent chapter.
- **Bounds invariant.** Zero invented chapter or verse numbers outside the actual input texts.
- **Consensus check.** Worker A and Worker B must agree on both target coordinates and relation kinds. Any mismatch routes that chapter to the dispute queue instead of silently picking a winner.
- **Upstream diff.** Compare the consensus alignment against Copenhagen Alliance `.json` and STEPBible TVTMS. Confirmations boost confidence; disagreements produce an explicit patch candidate or dispute record.

## Data access and usage boundary

YouVersion has clearance to use LLMs to compare blocks of verses across YouVersion Platform Bibles for structural versification alignment. The boundary is simple and strict:

- **Allowed:** Fetching chapter/verse blocks transiently into `.cache/` via the YouVersion Platform API (`tools/yvp/fetch_chapter_pair.py` with `YVP_APP_KEY`) or open-licensed corpora, comparing blocks between translations with LLMs to verify or discover verse mappings, and committing the resulting **text-free** structural profiles, patches, and conformance vectors.
- **Not allowed:** Training models on Bible text, scraping or redistributing Bible text, generating authoritative end-user commentary, or committing any Scripture text into git. `tools/validate_repo.py` fails CI if any committed JSON contains text fields (`text`, `verseText`, `content`, `usfm`, `usx`, `html`).

### Running against YouVersion Platform Bibles

The public YouVersion Platform catalog (1,479 Bibles across 1,259 languages) is indexed in `data/yvp/catalog.json`. Supply `YVP_APP_KEY` via the environment.

First extraction creates a new registry file and a `.cache/swarm/tasks/` packet.
For an existing numeric edition ID, even after an abbreviation change, the
extractor writes a **draft** to `.cache/yvp/drafts/` and a separate packet to
`.cache/yvp/tasks/`. Their `fingerprint` values should match. A fresh index
does not include prior mapping decisions, omissions, abstentions or all printed
bridges. Compare the draft with the registry and review differences in place;
do not copy the draft over the registered edition.

`python3 tools/yvp/batch_extract.py --limit 10` skips existing IDs before
applying the limit. `--refresh` includes them as drafts (the old `--overwrite`
spelling now has the same safe behavior). New editions still go into the registry.
The batch exits nonzero if any selected extraction fails, including empty indexes.

The extractor, omission and boundary probes, and chapter-pair fetcher share
`tools/yvp/passage_markers.py`. A hyphenated `v` and a matching `v`/`ev` pair
describe the same printed unit. Only consecutive repetitions count as paragraph
continuations. Nested notes contribute neither markers nor witness text.
Bracketed labels are omission evidence, not printed witnesses. Conflicting
endpoints, overlapping units and backwards jumps require review; do not edit
the packet to force it through. For an expected absent OT chapter, only a 404
or an explicitly empty `content` string confirms absence. A successful response
with unfamiliar markup is insufficient.

```bash
# 1. Extract a structural draft and flag divergent chapters
python3 tools/yvp/extract_profile.py --bible-id 111 --probe-omissions

# 2. Fetch a local side-by-side chapter block pair into .cache/ (never committed)
YVP_APP_KEY=... python3 tools/yvp/fetch_chapter_pair.py \
  --target-id 51 --anchor-id 3034 --book PSA --chapters 51 \
  --out .cache/swarm/pairs/yvp-51-PSA-51.json

# 3. After two independent worker agents align the pair, adjudicate deterministically
python3 tools/swarm/adjudicate.py \
  --worker-a .cache/swarm/runs/worker_a.json \
  --worker-b .cache/swarm/runs/worker_b.json \
  --manifest .cache/swarm/runs/manifest.json
```

### Choosing the next YVP chapter

Run `python3 tools/swarm/triage.py --limit 10` from the repository root for the first ten items in each review queue. Use `--limit 0` for the complete JSON. The command reads local registry data and requires no Platform key.

* **Dual-agent verification.** Candidates have a chapter-count difference, a recorded bridge, an omission, or an edition mapping. Impact counts distinct verse numbers touched by these signals. A count difference contributes the positions between the two chapter maxima. Overlapping signals count once. A range crossing a chapter boundary contributes to each chapter it touches. A known divergence zone alone does not establish an edition-specific difference.
* **Ranking.** Score is the fingerprint cluster size multiplied by impact. Each row lists exactly the unverified profiles sharing the same chapter evidence and base scheme. A large cluster can contain an edition-specific bridge shared by only one member. The first profile in the sorted list is a reproducible starting point for inspection. Ties favor more matching profiles, followed by stable coordinate and profile order.
* **Human review and scholarly dispute registry.** A chapter with a recorded worker dispute goes to the human queue, even if the registry has no structural delta or a previous review. The queue ranks by distinct disputed source rows first, then by score. All scholarly disputes across edition chapters, base-scheme invariant clusters, and cross-edition policy questions live under `data/disputes/` conforming to `spec/schemas/dispute.schema.json`, indexed in `docs/DISPUTES.md`, and governed by `spec/dispute-policy.json`. Closing a dispute requires meeting the evidence bar for its `policyClass` (currently `human_required` across all three classes until golden-set calibration criteria are met): set `status` and `decision` to `resolved` (or `wontfix_intentional`), keep the runner's output under `adjudicatorDecision`, record `resolution` with `acceptedAlternativeId`, applied rules, witnesses, and rationale, append a new entry to `history[]` (prior entries are immutable and checked in CI), and run `python3 tools/disputes.py render && python3 tools/disputes.py check`. Label disputed rows as `dispute_resolved` in profile notes rather than `tier_1_llm_verified`. Triage reads only `yvp-*` records whose `decision` is `dispute`. Any human scholar or higher-capability swarm with stronger witness evidence can challenge a closed ruling by appending a `challenged` or `reopened` event to `history[]`.
* **Completed reviews.** After a full chapter reaches consensus, add its profile, book, chapter, emitted `chapterSignature` and audit path to `data/yvp/verified-chapters.json`. A changed chapter maximum, bridge, omission or mapping reopens the item. An edition’s review is never inherited by a cluster peer. Recheck the witness when an edition is revised without structural changes.

### Planning edition-specific work

The default queue groups structurally similar chapters. For scheduling, count
each edition separately **before** applying `--limit`:

```sh
python3 tools/swarm/triage.py --summary
python3 tools/swarm/triage.py --worklist paired --shard 1/4 --limit 10
python3 tools/swarm/triage.py --worklist humanReview --profile yvp-2692-nasb2020
```

Every pending edition-chapter has one next action. An edition can have several.

`targetMarkerCount` estimates source rows per worker, not base verses, elapsed
time or verified mappings. A bridge contributes one row, an omission contributes
none and a missing chapter contributes zero. A standalone verse zero is optional
and is not included in this estimate. Route totals cover all assigned chapters
before `--limit`; `selectedMarkerCount` covers only the returned worklist items.

* `humanReview`: an open edition dispute takes precedence over the other actions.
  Cross-edition policy decisions remain in [the registry](DISPUTES.md).
* `sourceGap`: the profile has no positive maximum for this chapter. Check the
  edition index and coverage first. A zero does not establish why the chapter
  is missing, and a verse comparison needs a source.
* `anchorGap`: the edition has a chapter but its base has no same-numbered one.
  Select a suitable witness or boundary window before comparing.
* `paired`: both tables have positive maxima. This is a candidate for comparison,
  not proof of alignment, API access or a valid anchor.

The first 1-based shard of four is `1/4`. Every chapter of a profile belongs to
the same shard (`SHA-256(profile ID) mod N`, plus one), so workers using the
same denominator can update distinct profiles. Sharding is stable across
changes in ranking and completed reviews. Coordinate edits to the shared review
ledger separately. Worklists return one `profile` per item and retain the
original signature. An evidence file under `docs/audits/` must exist, and the
ledger may contain only one entry per profile, book and chapter. An outdated
signature does not prevent the chapter from reappearing.

### Plan and rehearse comparison batches

`review_plan.py` starts from the same pending assignments and stable shards as
triage. It proposes a second edition, not a new mapping. No key is needed:

```sh
python3 tools/swarm/review_plan.py
python3 tools/swarm/review_plan.py --shard 1/4 --list candidate --limit 10
mkdir -p .cache/swarm
python3 tools/swarm/review_plan.py --profile yvp-83-jcb --chapter PSA.123 > .cache/swarm/plan.json
python3 tools/swarm/review_batch.py --rehearse --manifest .cache/swarm/plan.json
```

Omit the manifest on `--rehearse` to exercise every current candidate through
synthetic HTML, both marker checks and the pilot's packet builder. No files,
workers, requests, ledger entries or verification claims result. Totals in a
plan cover the chosen scope before `--list` and `--limit`; only `items` are
selected for a batch. Marker totals exclude optional standalone verse zero.

The planner keeps `humanReview` and `sourceGap` on hold. `indexDrift` needs
[fresh structural evidence](audits/yvp-index-reconciliation.md), and
`outsideCatalog` needs separate access checks. To choose a window, it starts
with the base chapter and includes chapters named in registered mapping
destinations. If the base lacks that chapter, it requires existing whole-verse
rules covering all numbered source positions. Multi-book or incomplete
windows need `manualWindow` review. It never derives an offset from counts.

A `candidate` uses a different public catalog ID on the same base, matching
base maxima across the entire window, without index drift, recorded bridges,
omissions, abstentions, disputes or overrides touching either side of those
chapters. Preference is same language, then English, then other languages,
breaking ties by numeric ID. `noPlainAnchor` means no such edition was found.
Catalog membership is not a license or guarantee of access. Check the witness
choice before fetching. Use the manual pilot for a different window, and
report `insufficient_context` whenever the proposed window is too narrow.

After authorizing the witnesses and supplying `YVP_APP_KEY` in the environment:

```sh
python3 tools/swarm/review_batch.py --fetch --manifest .cache/swarm/plan.json
python3 tools/swarm/review_batch.py --check --manifest .cache/swarm/plan.json
plan_id=$(python3 -c 'import json; print(json.load(open(".cache/swarm/plan.json"))["items"][0]["planId"])')
python3 tools/swarm/run_pilot.py chapter --profile yvp-83-jcb --chapter PSA.123 \
  --expect-plan "$plan_id" --pair ".cache/swarm/planned/$plan_id.json" \
  --prepare .cache/swarm/work.json
```

Only `--fetch` contacts the Platform. It accepts 1–25 distinct current
candidates, validates the entire selection before fetching and reuses shared
anchor chapters in memory during that run. Each successful pair is saved
privately under `.cache/swarm/planned/` after both marker checks. A failure
stops the batch; earlier pairs remain. Use `--resume` with `--fetch` only
when those pairs are still current. It rechecks existing files but cannot
detect a new textual revision with unchanged structure. `--check` is offline.
Discard private pairs and worker packets after review.

For an entire page, [prepare packets and compare independent responses](review-responses.md)
offline with `review_responses.py`. It checks collisions across chapters as
well as each pair. For chapters with no printed markers, use the separate
[source gap report](source-gaps.md) to compare whole index tables instead.

The chapter pilot recomputes the plan automatically for a pair carrying
`planId`. `--expect-plan` also pins the assignment externally. The digest
binds the target signature, both editions and the entire anchor window into
the worker packet ID. Do not edit a manifest, remove its ID or replace
missing markers to bypass a check. Regenerate plans after registry changes.

#### Scheduling more than one batch

Use `--batch N` for a numbered page of **candidates only**. It supports the
same `--profile` or `--shard I/N` scope. `--batch-size` accepts 1–25 pairs
(default 25). The ordinary `--list` mode still follows triage priority.
To prepare two pages offline:

```sh
mkdir -p .cache/swarm
python3 tools/swarm/review_plan.py --batch 1 > .cache/swarm/page1.json
schedule=$(python3 -c 'import json; print(json.load(open(".cache/swarm/page1.json"))["schedule"]["id"])')
python3 tools/swarm/review_plan.py --batch 2 --expect-schedule "$schedule" > .cache/swarm/page2.json
python3 tools/swarm/review_batch.py --rehearse --manifest .cache/swarm/page2.json
```

`schedule.count` is the number of pages. Keep the same scope, size and ID
when traversing them. The ID binds the full ordered candidate list. A change
to a later page can invalidate an earlier manifest. The batch runner rebuilds
the entire scheduled page before any request. When reviews change the queue,
start a new schedule at page one instead of resuming at an old page number.
The ID is a freshness check, not approval to use an edition.

The planner compares triage order with grouping identical anchor windows in
first-seen order. It groups only when that reduces total chapter reads. Each
batch starts with an empty in-memory cache. `schedule.batchChapterReads` is
the estimated number of distinct chapters needed on this page, not an HTTP
quota or an elapsed time. After the [index replay](audits/yvp-index-replay.md)
on 2026-12-24, 14,252 candidates fit 571 pages of up to 25 pairs. Grouping
reduced projected reads from 18,526 to 16,801. No verse text is shared between batches.

The larger candidate count reflects editions released from index review.
The 9,070 `sourceGap` entries have no usable source chapter. Of these,
8,625 are absent from the index and 445 have only a repeated editorial
notice. Do not schedule them as additional text comparisons or mark them
verified. The planner excludes chapters in a marker exception receipt as
anchors; nonempty receipt chapters that need review require manual windows.

### Applying chapter proposals to a draft

Use `tools/swarm/run_pilot.py --proposals-dir ...` with the **complete**
edition structure and a pair of `<BOOK>_<CH>.worker_a.json` and
`<BOOK>_<CH>.worker_b.json` files per flagged chapter. Target coordinates
must refer to the selected base scheme. A proposal pair is not a substitute
for collecting independent witness evidence.

- The runner checks the complete source list and anchor bounds. A proposed
  range must expand to exactly the ordered coordinates supplied by both
  workers. A gap, reversal, duplicate, missing chapter, mixed-book target
  list or collision with an earlier rule prevents application of the chapter.
- Multiple adjacent `merged` sources sharing one target become one `merge`
  range so that the inverse keeps every source. The older one-source
  `merged` form with multiple contiguous targets is also supported.
- A unanimous `unmapped` row becomes a source-side abstention, counted in
  `consensusAbstentionCount`. An `absent_canon` or `absent_textual_variant`
  claim requires separate structural evidence. The runner holds that chapter
  for review instead of inferring a canon change or an omission.
- [Local drafts](structural-import.md#from-an-import-to-a-reviewable-draft)
  start with `unmapped` guards for flagged chapters, scoped to the side(s)
  with numbered coordinates. Pending, disputed and rejected chapters retain
  those guards. Only successful consensus releases the chapter. Skipped
  markers are excluded from the worker input, so even in an accepted chapter
  they remain individually guarded until omission evidence is available.
  Check `skippedVerses`, `rejectedChapters`, `disputedChapters` and
  `pendingChapters` before using any draft.

Both worker files must be distinct, without duplicate JSON fields. If
either supplies review checks, both must supply complete checks for every
row. `verifiedCount` counts covered source units; `mappedCount` counts
nonempty target lists and `abstentionCount` counts `unmapped` rows only.
The draft runner also reserves identities when checking later subverse
claims, even though an identity is not stored as an override.

The separate `tools/swarm/apply_consensus.py` CLI accepts **prepared mapping
rules** (`status: "consensus"`, `mappings: [...]`), not raw adjudicator
responses or abstentions. Use `--dry-run` first. Replaying the same mapping
preserves the prior note; a conflicting source or inverse fails before writing.

### Running a chapter pilot

For a registered YVP edition, inspect a triage chapter without an API key
or any verse blocks:

```sh
python3 tools/swarm/run_pilot.py chapter --profile yvp-83-jcb --chapter PSA.123 --inspect
```

`--profile` loads the actual edition canon, sparse overrides, omissions,
bridges and base. The inspection prints expected target markers, triage
route, current review status and `chapterSignature`. `sourceGap` and
`humanReview` can be inspected but cannot start an automated comparison.
For `anchorGap`, choose a separately justified witness window. A `reviewed`
flag is historical evidence, not a new decision.

To prepare a worker packet from an existing pair, replace `--inspect` with
`--pair .cache/pilot/pair.json --prepare .cache/pilot/work.json`.
Pass `--expect-signature "$signature"` with the worklist's `chapterSignature`
to reject stale assignments. The pair must carry the correct numeric target ID
and a different anchor ID. The signature is bound into the worker packet ID,
so a changed mapping can invalidate replies even if the verse counts stay
the same. Use the same arguments with `--responses` or `--workers`. No pilot
command modifies the review ledger or registry.

For an unregistered structure or historical replay, use `--structure` and
`--base` instead of `--profile`. Only this mode accepts `--legacy-packet`.

The `chapter` subcommand of `tools/swarm/run_pilot.py` takes the output of `fetch_chapter_pair.py`, the target edition’s structure JSON (`maxVerses`, optional `skippedVerses` and `bridges`), and a compiled base scheme. A structure exported by `tools/extract_structure.py` from the matching edition also works. Keep verse blocks in the repository’s ignored `.cache/` directory.

The fetcher requires `--out` inside this checkout's `.cache/`. It never
prints the blocks. Target and anchor must be distinct editions. By default
the anchor uses the same book and chapters as the target. Use
`--anchor-chapters 2,3` to request a different comparison window, or
`--anchor-book CODE` to select another book when justified by the source
evidence. Supply each chapter list in increasing order without duplicates.
These options select witnesses; they do not assert a correspondence.
The fetcher replaces an existing packet only after both windows have been
read and checked. After a failed fetch, do not reuse an older packet by mistake.

For example, fetch Vulgata latina and ASV Psalm 147 using the app key already in your environment. The example below obtains the target book’s index using the same key and the repository’s index parser. Both witnesses have consecutive markers in the selected chapter.

```bash
mkdir -p .cache/pilot
python3 tools/yvp/fetch_chapter_pair.py --target-id 823 --anchor-id 12 \
  --book PSA --chapters 147 --out .cache/pilot/pair.json
PYTHONPATH=tools/yvp python3 - <<'PYTHON'
import json
import os
from pathlib import Path
from extract_profile import api_get, parse_index_structure

index = api_get("/v1/bibles/823/index", os.environ["YVP_APP_KEY"])
counts, _ = parse_index_structure(index)
Path(".cache/pilot/structure.json").write_text(json.dumps({"maxVerses": {"PSA": counts["PSA"]}}))
PYTHON
pilot=(python3 tools/swarm/run_pilot.py chapter --pair .cache/pilot/pair.json
       --structure .cache/pilot/structure.json --base data/compiled/schemes/vul.json
       --chapter PSA.147)
"${pilot[@]}" --prepare .cache/pilot/work.json
```

The runner checks the target markers against the structure and uses the existing prefilter to decide whether the chapter needs review. Give the prepared packet independently to two models. Ask each to cover every `targetVerses` marker once, treating it as a source row, and align it to coordinates from `anchorVerses`. Each response must contain the supplied `packetId` and an `alignments` array in the adjudicator’s format. A changed witness or comparison window invalidates old responses.

```bash
"${pilot[@]}" --responses .cache/pilot/worker-a.json .cache/pilot/worker-b.json
```

The packet includes the versioned alignment rubric in the digest. Each worker privately translates non-English blocks into English for comparison, checks the immediately preceding and following anchor verses for off-by-one errors, and verifies both ends of printed spans. Keep translations and reasoning inside the worker. Return one integer `confidence` (0–100) and two controlled fields, `adjacentCheck` and `boundaryCheck`, on every alignment. Each check accepts `verified`, `ambiguous`, or `insufficient_context`. Mark insufficient context when a needed neighbor lies outside the supplied window. A confirmed chapter opening or ending can be verified from the structural evidence.

The runner retains both scores and both check outcomes under `reviewChecks`. Any ambiguous or insufficient check sends the source row to dispute review, even when both models select the same coordinates. Different confidence scores alone allow consensus. Use `--legacy-packet` to replay archived responses against the original pre-rubric packet digest.

For an unattended run, pass `--workers /path/to/model-a /path/to/model-b` in place of `--prepare` or `--responses`. Each executable receives the same JSON packet on standard input and writes one JSON response to standard output. Configure each adapter for its intended model. The runner prints a structural decision. Exit code 0 means consensus, a prepared packet, or an unflagged chapter. Code 2 means a disagreement or a rejected alignment, and code 1 means input or execution failed. Review the anchor-to-base numbering before applying any agreed rule to a profile. Discard local verse blocks after verification.

On 2026-12-01, two independent models compared all nine Latin markers with the 20-marker ASV window. The prefilter flagged a chapter maximum of 9 against 20 in the Vulgate base. The adjudicator returned `tier_1_llm_verified` consensus on nine one-to-one mappings from Latin 147:1–9 to ASV 147:12–20. The packet ID was `704847a016f4153fc8516d98b39b29aee7911d4b193ddabf9e646991ac91d91e`. [Latin edition](https://www.bible.com/versions/823) · [ASV edition](https://www.bible.com/versions/12)

### Open-licensed reference anchors

- **Original-language anchors:** Open Scriptures Hebrew Bible (OSHB / WLC, CC BY 4.0), SBLGNT / OpenGNT, Rahlfs/Swete Septuagint open texts, Clementine Vulgate (PD).
- **Platform & open anchors:** Berean Standard Bible (`yvp-3034-bsb`, CC0/PD), World English Bible (`yvp-206-engwebus`, PD), Catholic Public Domain Version (`yvp-42-cpdv`, PD), Luther 1912 (`yvp-51-delut`), Louis Segond 1910 (`yvp-93-lsg`), plus the 1,479 Bibles in YouVersion Platform and 1,000+ open Bibles on eBible.org.

## What swarming solves first

1. **Repairing the seven standard schemes.** Use open-licensed anchor texts (BHS/WLC, LXX, Vulgate, Russian Synodal 1876, KJV, WEB) to resolve every defect found in `docs/audits/copenhagen-alliance-audit.md` with text-grounded proof.
2. **Validating TVTMS vs Copenhagen Alliance disagreements.** Where the two open standards disagree, run dual-model verification against open original-language and historical texts to adjudicate cleanly.
3. **Scaling to 1,000+ open-licensed translations.** Automatically generate and verify `TranslationProfile` JSON files across hundreds of languages from eBible.org, surfacing real-world hybrid versifications that no scholar has ever cataloged by hand.
