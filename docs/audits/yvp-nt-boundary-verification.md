# YouVersion Platform live NT boundary marker verification

Generated on 2026-12-01 by `tools/yvp/verify_nt_boundaries.py`.

This sweep inspects only `<span class="yv-v" ...>` HTML markers in memory (discarding all Scripture text immediately) across every extracted YouVersion Platform profile whose `maxVerseOverrides` flag high-frequency NT/Russian boundary chapters (`REV 12=17`, `3JN 1=14`, `2CO 13=13`, `1CO 5=12`, and `rsc` `ROM 14=23`/`ROM 16=27`/`ZEC 12=12`).

Separating explicit USFM verse bridges (`<span class="yv-v" ev="..." v="...">`) from true versification shifts prevents false propagation across clusters that share a chapter-maximum count for different reasons.

## Summary

- Candidate profiles inspected: **854**
- Profiles updated with verified bridges or overrides: **830**

| Finding | Profiles |
|---|---:|
| `bridge:1CO 5:12-13` | 495 |
| `override:REV 13:1->12:18-13:1` | 281 |
| `override:2CO 13=13(org)` | 225 |
| `bridge:REV 12:17-18` | 103 |
| `bridge:2CO 13:13-14` | 77 |
| `override:3JN 1:14->1:14-15` | 64 |
| `bridge:3JN 1:14-15` | 27 |
| `override:rsc ROM 16:25-27->14:24-26` | 4 |
| `bridge:ROM 16:23-24` | 3 |
| `bridge:ZEC 12:12-14` | 3 |
