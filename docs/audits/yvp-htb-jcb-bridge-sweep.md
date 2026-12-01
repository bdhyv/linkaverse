# YouVersion Platform terminal verse-bridge sweep

Probed **183** shorter-than-base chapters via live HTML structural markers (`<span class="yv-v" v="..." ev="...">`, zero Scripture text persisted).

- **Terminal-bridge truncations cleared:** 148 chapters across 2 profiles
- **Chapters with printed bridges detected:** 171
- **Profiles updated:** 2 (+497 bridges, -148 stale overrides)
- **Fetch errors (403/404/other):** 0

## Cleared terminal-bridge chapters (sample)

| Profile | Chapter | Index max | Base max | Detected bridges |
|---|---|---:|---:|---|
| `yvp-75-htb` | 1CH 1 | 51 | 54 | 1CH 1:51-54 |
| `yvp-83-jcb` | 1CH 1 | 51 | 54 | 1CH 1:1-4, 1CH 1:5-9, 1CH 1:11-12, 1CH 1:13-16, 1CH 1:20-23 ... |
| `yvp-75-htb` | 1CH 4 | 42 | 43 | 1CH 4:3-4, 1CH 4:11-12, 1CH 4:21-22, 1CH 4:32-33, 1CH 4:34-39 ... |
| `yvp-83-jcb` | 1CH 6 | 80 | 81 | 1CH 6:4-15, 1CH 6:19-21, 1CH 6:22-24, 1CH 6:25-27, 1CH 6:29-30 ... |
| `yvp-75-htb` | 1CH 11 | 26 | 47 | 1CH 11:5-6, 1CH 11:18-19, 1CH 11:24-25, 1CH 11:26-47 |
| `yvp-83-jcb` | 1CH 11 | 26 | 47 | 1CH 11:5-6, 1CH 11:18-19, 1CH 11:24-25, 1CH 11:26-47 |
| `yvp-75-htb` | 1CH 25 | 9 | 31 | 1CH 25:4-5, 1CH 25:6-7, 1CH 25:9-31 |
| `yvp-83-jcb` | 1CH 25 | 9 | 31 | 1CH 25:4-5, 1CH 25:6-7, 1CH 25:9-31 |
| `yvp-75-htb` | 1CH 26 | 31 | 32 | 1CH 26:2-3, 1CH 26:4-5, 1CH 26:6-7, 1CH 26:14-15, 1CH 26:20-22 ... |
| `yvp-83-jcb` | 1CH 26 | 31 | 32 | 1CH 26:2-3, 1CH 26:4-5, 1CH 26:6-7, 1CH 26:14-15, 1CH 26:20-22 ... |
| `yvp-83-jcb` | 1CO 5 | 12 | 13 | 1CO 5:3-4, 1CO 5:12-13 |
| `yvp-75-htb` | 1KI 9 | 27 | 28 | 1KI 9:2-3, 1KI 9:11-12, 1KI 9:17-18, 1KI 9:20-21, 1KI 9:27-28 |
| `yvp-83-jcb` | 1KI 9 | 27 | 28 | 1KI 9:2-3, 1KI 9:11-12, 1KI 9:17-18, 1KI 9:20-21, 1KI 9:27-28 |
| `yvp-75-htb` | 1KI 12 | 32 | 33 | 1KI 12:2-4, 1KI 12:13-14, 1KI 12:16-17, 1KI 12:23-24, 1KI 12:28-29 ... |
| `yvp-83-jcb` | 1KI 12 | 32 | 33 | 1KI 12:2-4, 1KI 12:13-14, 1KI 12:16-17, 1KI 12:23-24, 1KI 12:32-33 |
| `yvp-75-htb` | 1KI 22 | 53 | 54 | 1KI 22:20-21, 1KI 22:26-27, 1KI 22:32-33, 1KI 22:36-37, 1KI 22:43-44 ... |
| `yvp-83-jcb` | 1KI 22 | 52 | 53 | 1KI 22:32-33, 1KI 22:36-37, 1KI 22:52-53 |
| `yvp-75-htb` | 1SA 4 | 21 | 22 | 1SA 4:21-22 |
| `yvp-83-jcb` | 1SA 4 | 21 | 22 | 1SA 4:21-22 |
| `yvp-75-htb` | 1SA 9 | 26 | 27 | 1SA 9:9-11, 1SA 9:12-13, 1SA 9:26-27 |
| `yvp-83-jcb` | 1SA 9 | 26 | 27 | 1SA 9:9-11, 1SA 9:12-13, 1SA 9:26-27 |
| `yvp-83-jcb` | 1SA 21 | 14 | 15 | 1SA 21:14-15 |
| `yvp-75-htb` | 1SA 30 | 27 | 31 | 1SA 30:9-10, 1SA 30:11-12, 1SA 30:18-19, 1SA 30:27-31 |
| `yvp-83-jcb` | 1SA 30 | 27 | 31 | 1SA 30:9-10, 1SA 30:11-12, 1SA 30:18-19, 1SA 30:27-31 |
| `yvp-83-jcb` | 2CH 4 | 20 | 22 | 2CH 4:12-16, 2CH 4:17-18, 2CH 4:20-22 |
| `yvp-83-jcb` | 2CH 5 | 13 | 14 | 2CH 5:4-5, 2CH 5:7-8, 2CH 5:11-12, 2CH 5:13-14 |
| `yvp-75-htb` | 2CH 8 | 17 | 18 | 2CH 8:7-8, 2CH 8:17-18 |
| `yvp-83-jcb` | 2CH 8 | 17 | 18 | 2CH 8:7-8, 2CH 8:17-18 |
| `yvp-75-htb` | 2CH 16 | 13 | 14 | 2CH 16:13-14 |
| `yvp-83-jcb` | 2CH 16 | 13 | 14 | 2CH 16:13-14 |
| `yvp-75-htb` | 2CH 36 | 22 | 23 | 2CH 36:22-23 |
| `yvp-83-jcb` | 2CH 36 | 22 | 23 | 2CH 36:22-23 |
| `yvp-83-jcb` | 2KI 9 | 36 | 37 | 2KI 9:36-37 |
| `yvp-75-htb` | 2KI 23 | 36 | 37 | 2KI 23:31-32, 2KI 23:36-37 |
| `yvp-83-jcb` | 2KI 23 | 36 | 37 | 2KI 23:1-2, 2KI 23:31-32, 2KI 23:36-37 |
| `yvp-83-jcb` | 2PE 1 | 20 | 21 | 2PE 1:13-14, 2PE 1:17-18, 2PE 1:20-21 |
| `yvp-75-htb` | 2SA 3 | 38 | 39 | 2SA 3:9-10, 2SA 3:24-25, 2SA 3:33-34, 2SA 3:35-36, 2SA 3:38-39 |
| `yvp-75-htb` | 2SA 13 | 37 | 39 | 2SA 13:17-18, 2SA 13:23-24, 2SA 13:32-33, 2SA 13:37-39 |
| `yvp-83-jcb` | 2SA 13 | 37 | 39 | 2SA 13:17-18, 2SA 13:21-22, 2SA 13:23-24, 2SA 13:29-30, 2SA 13:32-33 ... |
| `yvp-83-jcb` | 2SA 17 | 28 | 29 | 2SA 17:2-3, 2SA 17:28-29 |
| `yvp-75-htb` | 2SA 23 | 24 | 39 | 2SA 23:11-12, 2SA 23:18-19, 2SA 23:24-39 |
| `yvp-83-jcb` | 2SA 23 | 24 | 39 | 2SA 23:11-12, 2SA 23:18-19, 2SA 23:24-39 |
| `yvp-83-jcb` | ACT 15 | 40 | 41 | ACT 15:26-27, ACT 15:28-29, ACT 15:34-35, ACT 15:40-41 |
| `yvp-75-htb` | AMO 5 | 25 | 27 | AMO 5:25-27 |
| `yvp-83-jcb` | AMO 5 | 25 | 27 | AMO 5:25-27 |
| `yvp-75-htb` | DAN 10 | 20 | 21 | DAN 10:20-21 |
| `yvp-83-jcb` | DAN 10 | 20 | 21 | DAN 10:5-6, DAN 10:20-21 |
| `yvp-75-htb` | DEU 4 | 48 | 49 | DEU 4:16-17, DEU 4:21-22, DEU 4:34-35, DEU 4:44-46, DEU 4:48-49 |
| `yvp-75-htb` | DEU 5 | 32 | 33 | DEU 5:2-4, DEU 5:9-10, DEU 5:26-27, DEU 5:32-33 |
| `yvp-75-htb` | DEU 16 | 21 | 22 | DEU 16:21-22 |
| `yvp-75-htb` | DEU 32 | 51 | 52 | DEU 32:40-41, DEU 32:44-47, DEU 32:48-50, DEU 32:51-52 |
| `yvp-75-htb` | DEU 34 | 11 | 12 | DEU 34:11-12 |
| `yvp-83-jcb` | DEU 34 | 11 | 12 | DEU 34:11-12 |
| `yvp-83-jcb` | ECC 1 | 16 | 18 | ECC 1:3-7, ECC 1:8-11, ECC 1:12-15, ECC 1:16-18 |
| `yvp-83-jcb` | ECC 2 | 24 | 26 | ECC 2:1-2, ECC 2:4-6, ECC 2:7-8, ECC 2:13-14, ECC 2:20-23 ... |
| `yvp-83-jcb` | ECC 5 | 19 | 20 | ECC 5:1-3, ECC 5:6-7, ECC 5:13-14, ECC 5:19-20 |
| `yvp-83-jcb` | ECC 8 | 16 | 17 | ECC 8:2-3, ECC 8:6-7, ECC 8:9-10, ECC 8:16-17 |
| `yvp-83-jcb` | EXO 8 | 31 | 32 | EXO 8:3-4, EXO 8:31-32 |
| `yvp-83-jcb` | EXO 16 | 35 | 36 | EXO 16:7-9, EXO 16:11-12, EXO 16:28-29, EXO 16:35-36 |
| `yvp-83-jcb` | EXO 17 | 15 | 16 | EXO 17:5-6, EXO 17:15-16 |
