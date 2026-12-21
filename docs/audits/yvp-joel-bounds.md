# Three-chapter Joel in seven Original-based profiles

This is a `tier_0_mechanical` correction to chapter limits only. It adds
no verse alignment, completed review or confidence upgrade.

The [Original table](../../data/compiled/schemes/org.json) has `JOL`
`[20,27,5,21]`. The original YVP index imports recorded 73 positions
across the first three chapters but omitted the zero override for chapter
four. Overlaying those sparse changes on Original exposed 21 extra positions
per edition (147 total).

## Evidence

Use the profile and compiled `org.json` **from the same extraction revision**:

- `d07d24e`: `yvp-75-htb`, `yvp-131-ost`, `yvp-916-nub`, `yvp-1111-skb`.
- `8836ddb`: `yvp-44-ces1613`, `yvp-49-da1871`, `yvp-1573-bbb`.

Reconstruct the canon-restricted table with
`tools/yvp/bridge_bounds.py::reconstruct_profile_max_verses`. The unmodified
overlay fails to reproduce each archived index fingerprint. With the inherited
`JOL 4` removed, all seven complete tables reproduce their archived fingerprints.
The three counts are `[20,27,26]` for DA1871 and `[20,32,21]` for the other
six. No chapter in any other book needs changing to reproduce those receipts.

Six fingerprints are unchanged. HTB has since had 62 terminal maxima extended
to the ends of its printed bridges. Each difference from the archived table
is accounted for by that edition's own `bridges` entry. Its fingerprint was
recomputed with those repairs retained and chapter four excluded.

## Limits and follow-up

The count difference does not establish where the contents move. Block
identity across the unverified third chapter in both directions and the six
editions' extra `JOL 2:28-32` on the way up to Original. Same-edition links
remain valid within the indexed limits. See the [conformance cases](../../conformance/v1/yvp-joel-bounds.json)
and [abstention policy](../abstention-policy.md). Require edition-specific
verification before applying any rules, even where counts resemble English.

The catalog replay went from 52 to 46 non-reproducing profiles out of 1,480.
HTB's previous fingerprint already matched the overlong table. A mismatch
alone does not identify a particular missing chapter. To list profiles for
fresh index review without rewriting any fingerprints, run from the repo root:

```sh
PYTHONPATH=tools/yvp python3 - <<'PY'
import json
import bridge_bounds as b
for path in sorted((b.ROOT / "registry/profiles").glob("yvp-*.json")):
    p = json.loads(path.read_text(encoding="utf-8"))
    table = b.reconstruct_profile_max_verses(p, b.scheme_maxima(p["baseScheme"]))
    if b.compute_fingerprint(table) != p["fingerprint"]:
        print(p["id"])
PY
```
