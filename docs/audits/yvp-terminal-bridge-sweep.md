# YouVersion Platform terminal verse-bridge sweep

Probed **58** shorter-than-base chapters via live HTML structural markers (`<span class="yv-v" v="..." ev="...">`, zero Scripture text persisted).

- **Terminal-bridge truncations cleared:** 58 chapters across 58 profiles
- **Chapters with printed bridges detected:** 58
- **Profiles updated:** 58 (+247 bridges, -58 stale overrides)
- **Fetch errors (403/404/other):** 0

## Cleared terminal-bridge chapters (sample)

| Profile | Chapter | Index max | Base max | Detected bridges |
|---|---|---:|---:|---|
| `yvp-10-apd` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:40-43 |
| `yvp-1106-lidntpo` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-1145-spp` | GEN 36 | 40 | 43 | GEN 36:20-21, GEN 36:40-43 |
| `yvp-1157-lbk` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-1229-adz` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:40-43 |
| `yvp-1298-bco` | GEN 36 | 40 | 43 | GEN 36:6-7, GEN 36:15-16, GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-1335-awx` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:15-16, GEN 36:29-30, GEN 36:40-43 |
| `yvp-1354-kpg` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-1355-wbp` | GEN 36 | 40 | 43 | GEN 36:6-8, GEN 36:10-13, GEN 36:15-16, GEN 36:18-19, GEN 36:20-21 ... |
| `yvp-1368-kpg` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-1399-mwpbiblepo` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:40-43 |
| `yvp-1410-xlapb` | GEN 36 | 40 | 43 | GEN 36:6-8, GEN 36:10-13, GEN 36:15-16, GEN 36:20-21, GEN 36:29-30 ... |
| `yvp-1450-ify` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:15-16, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30 ... |
| `yvp-1644-ktm` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-187-urdgvu` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:40-43 |
| `yvp-1887-urdgvr` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:40-43 |
| `yvp-1903-jaa` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:15-16, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30 ... |
| `yvp-1904-kwf` | GEN 36 | 40 | 43 | GEN 36:4-5, GEN 36:10-13, GEN 36:15-16, GEN 36:20-21, GEN 36:25-26 ... |
| `yvp-1909-rov` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-1919-yap` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-2018-krx` | GEN 36 | 40 | 43 | GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-2134-div` | GEN 36 | 40 | 43 | GEN 36:9-14, GEN 36:20-21, GEN 36:40-43 |
| `yvp-2375-makonde` | GEN 36 | 40 | 43 | GEN 36:31-32, GEN 36:40-43 |
| `yvp-2383-mur` | GEN 36 | 40 | 43 | GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:40-43 |
| `yvp-2429-arzeat` | GEN 36 | 31 | 43 | GEN 36:1-5, GEN 36:8-30, GEN 36:31-43 |
| `yvp-2441-beo` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-2443-mos` | GEN 36 | 40 | 43 | GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-2574-ndv` | GEN 36 | 40 | 43 | GEN 36:40-43 |
| `yvp-2639-ptu` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:31-39, GEN 36:40-43 |
| `yvp-289-tca` | GEN 36 | 40 | 43 | GEN 36:2-3, GEN 36:4-5, GEN 36:6-7, GEN 36:15-16, GEN 36:20-21 ... |
| `yvp-320-tsi` | GEN 36 | 40 | 43 | GEN 36:2-3, GEN 36:4-5, GEN 36:6-8, GEN 36:15-16, GEN 36:20-21 ... |
| `yvp-3230-mrn` | GEN 36 | 40 | 43 | GEN 36:15-16, GEN 36:29-30, GEN 36:40-43 |
| `yvp-3327-urdgvh` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:40-43 |
| `yvp-3351-apalgent` | GEN 36 | 40 | 43 | GEN 36:6-7, GEN 36:15-16, GEN 36:40-43 |
| `yvp-353-emp` | GEN 36 | 40 | 43 | GEN 36:4-5, GEN 36:6-7, GEN 36:15-16, GEN 36:20-21, GEN 36:40-43 |
| `yvp-3656-jra` | GEN 36 | 1 | 43 | GEN 36:1-43 |
| `yvp-3724-txa` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-3909-jkb` | GEN 36 | 1 | 43 | GEN 36:1-43 |
| `yvp-3920-sea` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-575-cni` | GEN 36 | 40 | 43 | GEN 36:6-8, GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-613-gub` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30, GEN 36:31-39 ... |
| `yvp-682-tfr` | GEN 36 | 40 | 43 | GEN 36:2-3, GEN 36:4-5, GEN 36:6-7, GEN 36:9-14, GEN 36:40-43 |
| `yvp-683-xavbp` | GEN 36 | 40 | 43 | GEN 36:31-39, GEN 36:40-43 |
| `yvp-720-hubdbl` | GEN 36 | 9 | 43 | GEN 36:1-4, GEN 36:6-8, GEN 36:9-43 |
| `yvp-73-hfa` | GEN 36 | 40 | 43 | GEN 36:2-3, GEN 36:15-16, GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-75-htb` | GEN 36 | 40 | 43 | GEN 36:6-8, GEN 36:10-12, GEN 36:13-14, GEN 36:15-16, GEN 36:18-19 ... |
| `yvp-83-jcb` | GEN 36 | 40 | 43 | GEN 36:2-3, GEN 36:6-8, GEN 36:10-12, GEN 36:13-14, GEN 36:15-16 ... |
| `yvp-842-bjr` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:15-16, GEN 36:20-21, GEN 36:25-26, GEN 36:29-30 ... |
| `yvp-859-ctubi` | GEN 36 | 40 | 43 | GEN 36:2-3, GEN 36:10-12, GEN 36:15-16, GEN 36:20-21, GEN 36:40-43 |
| `yvp-86-klb` | GEN 36 | 40 | 43 | GEN 36:10-13, GEN 36:40-43 |
| `yvp-866-iou` | GEN 36 | 40 | 43 | GEN 36:6-7, GEN 36:15-16, GEN 36:20-21, GEN 36:29-30, GEN 36:40-43 |
| `yvp-867-tbg` | GEN 36 | 40 | 43 | GEN 36:6-7, GEN 36:15-16, GEN 36:18-19, GEN 36:20-21, GEN 36:25-26 ... |
| `yvp-9-ccb` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:40-43 |
| `yvp-928-mbb` | GEN 36 | 40 | 43 | GEN 36:29-30, GEN 36:40-43 |
| `yvp-943-gaw` | GEN 36 | 40 | 43 | GEN 36:10-14, GEN 36:40-43 |
| `yvp-969-atantpo` | GEN 36 | 40 | 43 | GEN 36:15-16, GEN 36:29-30, GEN 36:40-43 |
| `yvp-978-aey` | GEN 36 | 40 | 43 | GEN 36:2-3, GEN 36:10-13, GEN 36:20-21, GEN 36:40-43 |
| `yvp-994-byr` | GEN 36 | 1 | 43 | GEN 36:1-43 |
