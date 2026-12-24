# Offline batch review

`tools/swarm/review_responses.py` prepares private packets for two independent
reviewers or compares their saved answers. It needs no key or network access.
It does not run reviewers, approve evidence, or update profiles, disputes or
the review ledger.

## Prepare a batch

From the repository root, use a current [scheduled page or candidate list](swarm-verification.md#plan-and-rehearse-comparison-batches)
with 1–25 distinct candidates. If you already have a manifest and the matching
private pairs, skip the planning and fetch steps and use those paths below.

```sh
umask 077
mkdir -p .cache/swarm
work=$(mktemp -d .cache/swarm/review.XXXXXXXX)
python3 tools/swarm/review_plan.py --batch 1 --batch-size 5 > "$work/plan.json"
```

Alternatively, generate the manifest with `--list candidate --limit 5`.
Check the proposed witnesses and access permissions. **Only the following
fetch step is online** and requires `YVP_APP_KEY` in the environment:

```sh
python3 tools/swarm/review_batch.py --manifest "$work/plan.json" \
  --directory "$work/pairs" --fetch
```

Prepare one common packet per chapter:

```sh
python3 tools/swarm/review_responses.py --manifest "$work/plan.json" \
  --directory "$work/pairs" --prepare "$work/packets"
mkdir "$work/a" "$work/b"
```

Pairs, packets and responses must stay under the repository `.cache/`.
Each uses the same filename, `<planId>.json`, in its own directory. Both
modes revalidate the manifest, plan IDs, editions and complete marker windows.
Preparation checks the whole batch before writing any owner-only packets and
refuses existing destinations. Use a fresh directory for a rerun.

## Compare two independent responses

Give each authorized reviewer the same packet independently. Follow its
rubric and [chapter pilot response format](swarm-verification.md): return
`packetId` and `alignments`, covering each `targetVerses` marker once with
`source`, `targets`, `kind`, integer `confidence` (0–100), `adjacentCheck`
and `boundaryCheck`. Use `verified`, `ambiguous` or `insufficient_context`
for each check. If an answer also echoes `planId`, it must match. Never
include quotations, translations or explanations.

Save one answer per reviewer in `a/` and `b/`. Do not share files or use
links between them. Distinct files cannot by themselves prove independence.

```sh
python3 tools/swarm/review_responses.py --manifest "$work/plan.json" \
  --directory "$work/pairs" --responses "$work/a" "$work/b"
```

Comparison rebuilds each packet from the pair, so an edited witness can
invalidate old answers even if its markers still match. JSON on stdout
contains `counts` and ordered `items`. Consensus includes structural
`alignments` and both reviewers' `reviewChecks`. Disagreements and uncertain
checks produce `dispute`; absent answers produce `missing`; malformed,
wrong-packet or rejected answers produce `invalid`.

If two unanimous chapters of one edition claim overlapping base coordinates,
both results become `conflict` and no longer count toward consensus. This
includes identity claims and whole verses overlapping subverse parts, but
not different parts of the same verse. Only the submitted batch is compared:
check other pages and existing decisions before applying anything.

- Exit 0: packets prepared, or every chapter reached consensus.
- Exit 1: batch failure (such as stale schedule, bad pair or conflicting paths).
  Check inputs privately; regenerate stale manifests instead of editing IDs.
- Exit 2: comparison completed with at least one non-consensus chapter, or
  incorrect CLI usage (no JSON report).

Consensus is a proposal, not a verification tier. Review the anchor-to-base
numbering and unresolved chapters separately. After review, discard all
private pairs, packets and responses. For the dedicated temporary directory
above, confirm its path and remove only that run:

```sh
printf '%s\n' "$work"
rm -r -- "${work:?}"
```
