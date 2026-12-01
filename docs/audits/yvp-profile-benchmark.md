# YVP profile benchmark

Examined 1,475 profiles. 1,240 have structural probes. The edition-aware result differs in 67,588 of 280,578 probes.

| Probe | Tested | Changed |
|---|---:|---:|
| range | 63,617 | 32,831 |
| point | 216,961 | 34,757 |
| bridge | 44,851 | 44,851 |
| chapterMaximum | 219,556 | 6,566 |
| chapterShiftMapping | 4,549 | 4,549 |
| mapping | 19,761 | 19,761 |
| omission | 1,586 | 1,586 |

The edition-aware arm caught 793 recorded omissions. 18,468 point probes returned a printed bridge. 4,549 probes at explicit chapter-shifting mappings changed.

Each probe is unique per edition, direction and reference. Trigger rows overlap. Both arms use the edition’s base as the reference system. Each probe compares base-only resolution with a single profile hop in the relevant direction. The corpus contains every recorded bridge, omission, mapping and chapter-count difference, their component points and ranges around their boundaries. Changes measure resolver behavior against checked-in structure. Text alignment requires independent witness verification.

## Highest-impact unresolved chapter differences

Ranked by edition-coordinate pairs that still land outside the destination chapter maximum. Each example identifies a profile and an input for follow-up.

| Chapter | Direction | Profiles | Unresolved points | Example |
|---|---|---:|---:|---|
| PSA 119 | toProfile | 17 | 1,766 | yvp-1214-knf · PSA 119:1 |
| NUM 7 | toProfile | 16 | 1,424 | yvp-1350-cpyb · NUM 7:1 |
| PSA 78 | toProfile | 22 | 1,383 | yvp-1214-knf · PSA 78:1 |
| PSA 18 | toProfile | 24 | 1,086 | yvp-1245-twg · PSA 18:1 |
| EXO 29 | toProfile | 23 | 1,056 | yvp-1214-knf · EXO 29:1 |
| EXO 28 | toProfile | 27 | 986 | yvp-1214-knf · EXO 28:1 |
| JOS 15 | toProfile | 15 | 945 | yvp-1350-cpyb · JOS 15:1 |
| EXO 30 | toProfile | 26 | 917 | yvp-1214-knf · EXO 30:1 |
| PSA 106 | toProfile | 20 | 908 | yvp-1214-knf · PSA 106:1 |
| GEN 36 | toProfile | 70 | 847 | yvp-10-apd · GEN 36:41 |
| JOS 19 | toProfile | 18 | 820 | yvp-1350-cpyb · JOS 19:1 |
| EXO 21 | toProfile | 25 | 791 | yvp-1214-knf · EXO 21:1 |
| EXO 36 | toProfile | 24 | 784 | yvp-1245-twg · EXO 36:1 |
| NUM 4 | toProfile | 16 | 784 | yvp-1350-cpyb · NUM 4:1 |
| PSA 89 | toProfile | 18 | 775 | yvp-1214-knf · PSA 89:1 |
| EXO 26 | toProfile | 26 | 755 | yvp-1214-knf · EXO 26:1 |
| NUM 1 | toProfile | 14 | 749 | yvp-1350-cpyb · NUM 1:10 |
| NUM 3 | toProfile | 21 | 743 | yvp-1350-cpyb · NUM 3:1 |
| EXO 25 | toProfile | 24 | 732 | yvp-1214-knf · EXO 25:1 |
| PSA 105 | toProfile | 18 | 725 | yvp-1214-knf · PSA 105:1 |

Reproduce this table with `python3 tools/yvp/benchmark_profiles.py --format markdown`. Use `--format json` for the complete ranking and counts by resolver status.
