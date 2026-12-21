# YVP profile benchmark

Examined 1,480 profiles. 1,245 have structural probes. The edition-aware result differs in 285,156 of 286,153 probes.

| Probe | Tested | Changed |
|---|---:|---:|
| range | 66,028 | 65,900 |
| point | 220,125 | 219,256 |
| bridge | 49,660 | 49,658 |
| chapterMaximum | 216,874 | 215,879 |
| chapterShiftMapping | 4,753 | 4,753 |
| mapping | 21,708 | 21,708 |
| omission | 1,652 | 1,652 |

The edition-aware arm caught 826 recorded omissions. 20,950 point probes returned a printed bridge. 4,753 probes at explicit chapter-shifting mappings changed. 0 probes leaked an out-of-bounds target (including printed bridges). Both arms returned the same `unmapped` result for 997 probes. These are not counted as changes.

Each probe is unique per edition, direction and reference. Trigger rows overlap. Both arms use the edition’s base as the reference system. Each probe compares base-only resolution with a single profile hop in the relevant direction. The corpus contains every recorded bridge, omission, mapping and chapter-count difference, their component points and ranges around their boundaries. Changes measure resolver behavior against checked-in structure. Text alignment requires independent witness verification.

## Highest-impact unresolved chapter differences

Ranked by unmapped single coordinates at chapter-maximum differences (abstaining honestly as `unmapped` rather than leaking out-of-bounds targets). Each example identifies a profile and an input for follow-up.

| Chapter | Direction | Profiles | Unresolved points | Example |
|---|---|---:|---:|---|
| PSA 119 | toProfile | 17 | 1,766 | yvp-1214-knf · PSA 119:1 |
| NUM 7 | toProfile | 16 | 1,424 | yvp-1350-cpyb · NUM 7:1 |
| PSA 78 | toProfile | 21 | 1,382 | yvp-1214-knf · PSA 78:1 |
| PSA 18 | toProfile | 23 | 1,085 | yvp-1245-twg · PSA 18:1 |
| EXO 29 | toProfile | 23 | 1,056 | yvp-1214-knf · EXO 29:1 |
| EXO 28 | toProfile | 27 | 986 | yvp-1214-knf · EXO 28:1 |
| JOS 15 | toProfile | 15 | 945 | yvp-1350-cpyb · JOS 15:1 |
| EXO 30 | toProfile | 26 | 917 | yvp-1214-knf · EXO 30:1 |
| PSA 106 | toProfile | 20 | 908 | yvp-1214-knf · PSA 106:1 |
| JOS 19 | toProfile | 18 | 820 | yvp-1350-cpyb · JOS 19:1 |
| EXO 21 | toProfile | 25 | 791 | yvp-1214-knf · EXO 21:1 |
| NUM 4 | toProfile | 16 | 784 | yvp-1350-cpyb · NUM 4:1 |
| EXO 36 | toProfile | 23 | 783 | yvp-1245-twg · EXO 36:1 |
| PSA 89 | toProfile | 18 | 775 | yvp-1214-knf · PSA 89:1 |
| EXO 26 | toProfile | 26 | 755 | yvp-1214-knf · EXO 26:1 |
| NUM 1 | toProfile | 14 | 749 | yvp-1350-cpyb · NUM 1:10 |
| NUM 3 | toProfile | 21 | 743 | yvp-1350-cpyb · NUM 3:1 |
| EXO 25 | toProfile | 24 | 732 | yvp-1214-knf · EXO 25:1 |
| PSA 105 | toProfile | 18 | 725 | yvp-1214-knf · PSA 105:1 |
| NUM 26 | toProfile | 16 | 720 | yvp-1350-cpyb · NUM 26:1 |

Reproduce this table with `python3 tools/yvp/benchmark_profiles.py --format markdown`. Use `--format json` for the complete ranking and counts by resolver status.
