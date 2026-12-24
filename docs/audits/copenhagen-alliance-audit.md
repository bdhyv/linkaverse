# Copenhagen Alliance standard versification audit

Generated on 2026-12-24 by `tools/audit_upstream.py` against `nida-institute/versification` at `519af776ab65d89a51e37f750779250f940459ef` (`versification-mappings/standard-mappings/*.json`).

## Summary

| Scheme | Books | Rules | Partial | Source OOB | Target OOB | Uneven ranges | Dup sources | Target collisions | Unaccounted ch diffs | Dropped org verses |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `org` | 95 | 8 | 0 | 1 | 8 | 0 | 0 | 1 | 0 | 0 |
| `eng` | 92 | 265 | 0 | 2 | 9 | 0 | 0 | 12 | 21 | 4 |
| `lxx` | 89 | 267 | 74 | 3 | 1 | 0 | 62 | 63 | 16 | 3 |
| `vul` | 86 | 475 | 0 | 1 | 2 | 3 | 7 | 160 | 81 | 13 |
| `rsc` | 66 | 231 | 0 | 0 | 0 | 2 | 4 | 5 | 2 | 1 |
| `rso` | 79 | 374 | 0 | 73 | 1 | 2 | 6 | 22 | 67 | 3 |
| `ethiopian_custom` | 30 | 217 | 0 | 119 | 2 | 4 | 2 | 2 | 303 | 2 |

## `org`

### Source out of bounds (1)

- `S3Y 1:38-68` -> `DAG 3:60-90` (scheme max=67; 1 invalid, e.g. `S3Y 1:68`)

### Target out of bounds (8)

- `S3Y 1:1-29` -> `DAG 3:24-52` (org max=None; 29 invalid, e.g. `DAG 3:24, DAG 3:25, DAG 3:26, DAG 3:27, DAG 3:28`)
- `S3Y 1:30-31` -> `DAG 3:52-53` (org max=None; 2 invalid, e.g. `DAG 3:52, DAG 3:53`)
- `S3Y 1:33` -> `DAG 3:54` (org max=None; 1 invalid, e.g. `DAG 3:54`)
- `S3Y 1:32` -> `DAG 3:55` (org max=None; 1 invalid, e.g. `DAG 3:55`)
- `S3Y 1:34-35` -> `DAG 3:56-57` (org max=None; 2 invalid, e.g. `DAG 3:56, DAG 3:57`)
- `S3Y 1:37` -> `DAG 3:58` (org max=None; 1 invalid, e.g. `DAG 3:58`)
- `S3Y 1:36` -> `DAG 3:59` (org max=None; 1 invalid, e.g. `DAG 3:59`)
- `S3Y 1:38-68` -> `DAG 3:60-90` (org max=None; 31 invalid, e.g. `DAG 3:60, DAG 3:61, DAG 3:62, DAG 3:63, DAG 3:64`)

## `eng`

### Source out of bounds (2)

- `ESG 8:37-41` -> `ESG 8:13-17` (scheme max=39; 2 invalid, e.g. `ESG 8:40, ESG 8:41`)
- `ESG 10:14` -> `ESG 10:3l` (scheme max=13; 1 invalid, e.g. `ESG 10:14`)

### Target out of bounds (9)

- `BAR 6:1-73` -> `LJE 1:1-73` (org max=72; 1 invalid, e.g. `LJE 1:73`)
- `S3Y 1:1-29` -> `DAG 3:24-52` (org max=None; 29 invalid, e.g. `DAG 3:24, DAG 3:25, DAG 3:26, DAG 3:27, DAG 3:28`)
- `S3Y 1:30-31` -> `DAG 3:52-53` (org max=None; 2 invalid, e.g. `DAG 3:52, DAG 3:53`)
- `S3Y 1:33` -> `DAG 3:54` (org max=None; 1 invalid, e.g. `DAG 3:54`)
- `S3Y 1:32` -> `DAG 3:55` (org max=None; 1 invalid, e.g. `DAG 3:55`)
- `S3Y 1:34-35` -> `DAG 3:56-57` (org max=None; 2 invalid, e.g. `DAG 3:56, DAG 3:57`)
- `S3Y 1:37` -> `DAG 3:58` (org max=None; 1 invalid, e.g. `DAG 3:58`)
- `S3Y 1:36` -> `DAG 3:59` (org max=None; 1 invalid, e.g. `DAG 3:59`)
- `S3Y 1:38-68` -> `DAG 3:60-90` (org max=None; 31 invalid, e.g. `DAG 3:60, DAG 3:61, DAG 3:62, DAG 3:63, DAG 3:64`)

### Unaccounted chapter verse-count diffs vs `org` (21)

- `1ES 1`: `eng` max=58, `org` max=55
- `1ES 2`: `eng` max=30, `org` max=26
- `1ES 5`: `eng` max=73, `org` max=71
- `1ES 6`: `eng` max=34, `org` max=33
- `1ES 8`: `eng` max=96, `org` max=92
- `2CO 13`: `eng` max=14, `org` max=13
- `ACT 19`: `eng` max=41, `org` max=40
- `BAR 1`: `eng` max=21, `org` max=22
- `BAR 3`: `eng` max=37, `org` max=38
- `JDT 15`: `eng` max=13, `org` max=14
- `NUM 25`: `eng` max=18, `org` max=19
- `SIR 20`: `eng` max=32, `org` max=31
- `SIR 33`: `eng` max=31, `org` max=33
- `SIR 35`: `eng` max=20, `org` max=24
- `SIR 36`: `eng` max=26, `org` max=27
- `SIR 41`: `eng` max=23, `org` max=27
- `TOB 5`: `eng` max=21, `org` max=23
- `TOB 6`: `eng` max=17, `org` max=19
- `TOB 7`: `eng` max=18, `org` max=17
- `TOB 10`: `eng` max=13, `org` max=14
- `WIS 17`: `eng` max=21, `org` max=20

### Dropped `org` verses in shifted chapters (4)

- `PSA 51` (org max=21): skipped org verse(s) `1`
- `PSA 52` (org max=11): skipped org verse(s) `1`
- `PSA 54` (org max=9): skipped org verse(s) `1`
- `PSA 60` (org max=14): skipped org verse(s) `1`

## `lxx`

### Source out of bounds (3)

- `DAG 5:1-31` -> `DAN 5:1-31` (scheme max=30; 1 invalid, e.g. `DAG 5:31`)
- `EZR 13:1-38` -> `NEH 3:1-38` (scheme max=37; 1 invalid, e.g. `EZR 13:38`)
- `2ES 10:1-60` -> `EZA 8:1-60` (scheme max=59; 1 invalid, e.g. `2ES 10:60`)

### Target out of bounds (1)

- `DAG 5:1-31` -> `DAN 5:1-31` (org max=30; 1 invalid, e.g. `DAN 5:31`)

### Duplicate source references (62)

- `DAG 4:1`: `DAG 4:1-3 -> DAN 3:31-33`; `DAG 4:1-2 -> DAN 4:4-5`
- `DAG 4:2`: `DAG 4:1-3 -> DAN 3:31-33`; `DAG 4:1-2 -> DAN 4:4-5`
- `DAG 5:1`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:2`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:3`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:4`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:5`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:6`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:7`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:8`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:9`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:10`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:11`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:12`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:13`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:14`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:15`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:16`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:17`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- `DAG 5:18`: `DAG 5:1-30 -> DAN 5:1-30`; `DAG 5:1-31 -> DAN 5:1-31`
- ... and 42 more.

### Unaccounted chapter verse-count diffs vs `org` (16)

- `1KI 4`: `lxx` max=19, `org` max=20
- `1KI 6`: `lxx` max=36, `org` max=38
- `1KI 7`: `lxx` max=50, `org` max=51
- `1SA 17`: `lxx` max=54, `org` max=58
- `1SA 18`: `lxx` max=29, `org` max=30
- `EXO 37`: `lxx` max=21, `org` max=29
- `EXO 38`: `lxx` max=27, `org` max=31
- `ISA 2`: `lxx` max=21, `org` max=22
- `ISA 56`: `lxx` max=11, `org` max=12
- `JOS 8`: `lxx` max=29, `org` max=35
- `JOS 10`: `lxx` max=42, `org` max=43
- `JOS 13`: `lxx` max=32, `org` max=33
- `JSA 19`: `lxx` max=45, `org` max=51
- `NUM 6`: `lxx` max=26, `org` max=27
- `NUM 25`: `lxx` max=18, `org` max=19
- `PRO 18`: `lxx` max=22, `org` max=24

### Dropped `org` verses in shifted chapters (3)

- `EXO 39` (org max=43): skipped org verse(s) `11, 12`
- `JER 25` (org max=38): skipped org verse(s) `14`
- `JER 39` (org max=18): skipped org verse(s) `4, 5, 6, 7, 8, 9, 10, 11, 12, 13`

## `vul`

### Uneven ranges (3)

- `DAG 3:52-23` -> `S3Y 1:30-31` (source len=-28, target len=2)
- `DAG 13:1-63` -> `SUS 1:63` (source len=63, target len=1)
- `DAG 14:1-42` -> `BEL 1:42` (source len=42, target len=1)

### Source out of bounds (1)

- `JON 1:17` -> `JON 2:1` (scheme max=16; 1 invalid, e.g. `JON 1:17`)

### Target out of bounds (2)

- `DAG 3:60-90` -> `S3Y 1:38-68` (org max=67; 1 invalid, e.g. `S3Y 1:68`)
- `DAG 5:1-31` -> `DAN 5:1-31` (org max=30; 1 invalid, e.g. `DAN 5:31`)

### Duplicate source references (7)

- `1MA 1:31`: `1MA 1:6-31 -> 1MA 1:5-30`; `1MA 1:31 -> 1MA 1:30`
- `ISA 9:20`: `ISA 9:2-21 -> ISA 9:1-20`; `ISA 9:20 -> ISA 9:20`
- `ISA 9:21`: `ISA 9:2-21 -> ISA 9:1-20`; `ISA 9:21 -> ISA 9:20`
- `PSA 9:22`: `PSA 9:22 -> PSA 10:0`; `PSA 9:22-39 -> PSA 10:1-18`
- `PSA 12:1`: `PSA 12:0-1 -> PSA 13:0-1`; `PSA 12:1 -> PSA 13:2`
- `PSA 113:9`: `PSA 113:9 -> PSA 115:0`; `PSA 113:9-26 -> PSA 115:1-18`
- `SNG 1:1`: `SNG 1:1 -> SNG 1:1`; `SNG 1:1-16 -> SNG 1:2-17`

### Unaccounted chapter verse-count diffs vs `org` (81)

- `1ES 9`: `vul` max=56, `org` max=55
- `2ES 5`: `vul` max=55, `org` max=56
- `2ES 7`: `vul` max=139, `org` max=140
- `2ES 10`: `vul` max=60, `org` max=59
- `2ES 14`: `vul` max=47, `org` max=48
- `JDT 1`: `vul` max=12, `org` max=16
- `JDT 2`: `vul` max=18, `org` max=28
- `JDT 3`: `vul` max=15, `org` max=10
- `JDT 4`: `vul` max=17, `org` max=15
- `JDT 5`: `vul` max=29, `org` max=24
- `JDT 7`: `vul` max=25, `org` max=32
- `JDT 8`: `vul` max=34, `org` max=36
- `JDT 9`: `vul` max=19, `org` max=14
- `JDT 10`: `vul` max=20, `org` max=23
- `JDT 11`: `vul` max=21, `org` max=23
- `JDT 13`: `vul` max=31, `org` max=20
- `JDT 14`: `vul` max=18, `org` max=19
- `JDT 15`: `vul` max=15, `org` max=14
- `JDT 16`: `vul` max=31, `org` max=25
- `NUM 25`: `vul` max=18, `org` max=19
- `SIR 1`: `vul` max=40, `org` max=30
- `SIR 2`: `vul` max=23, `org` max=18
- `SIR 3`: `vul` max=34, `org` max=31
- `SIR 4`: `vul` max=36, `org` max=31
- `SIR 5`: `vul` max=18, `org` max=15
- `SIR 7`: `vul` max=40, `org` max=36
- `SIR 8`: `vul` max=22, `org` max=19
- `SIR 9`: `vul` max=25, `org` max=18
- `SIR 10`: `vul` max=34, `org` max=31
- `SIR 11`: `vul` max=36, `org` max=34
- ... and 51 more.

### Dropped `org` verses in shifted chapters (13)

- `1ES 1` (org max=55): skipped org verse(s) `6, 7, 8, 9, 10`
- `1ES 2` (org max=26): skipped org verse(s) `9, 20, 25`
- `1ES 3` (org max=24): skipped org verse(s) `16`
- `1ES 4` (org max=63): skipped org verse(s) `12, 13, 14, 15, 16, 17, 18, 19, 20, 21`
- `1ES 5` (org max=71): skipped org verse(s) `56, 70`
- `1ES 8` (org max=92): skipped org verse(s) `7, 8, 9, 10, 11, 12, 15, 16, 17, 18`
- `1MA 1` (org max=64): skipped org verse(s) `34`
- `JOS 21` (org max=45): skipped org verse(s) `38`
- `MIC 5` (org max=14): skipped org verse(s) `10`
- `PSA 16` (org max=11): skipped org verse(s) `10`
- `PSA 44` (org max=27): skipped org verse(s) `22`
- `PSA 56` (org max=14): skipped org verse(s) `11`
- `WIS 19` (org max=22): skipped org verse(s) `21`

## `rsc`

### Uneven ranges (2)

- `PSA 89:0-1` -> `PSA 90:0` (source len=2, target len=1)
- `PSA 141:0` -> `PSA 142:0-1` (source len=1, target len=2)

### Duplicate source references (4)

- `PSA 9:22`: `PSA 9:22 -> PSA 10:0`; `PSA 9:22-39 -> PSA 10:1-18`
- `PSA 86:2`: `PSA 86:2 -> PSA 87:1`; `PSA 86:2-7 -> PSA 87:2-7`
- `PSA 89:6`: `PSA 89:2-6 -> PSA 90:1-5`; `PSA 89:6 -> PSA 90:6`
- `PSA 113:9`: `PSA 113:9 -> PSA 115:0`; `PSA 113:9-26 -> PSA 115:1-18`

### Unaccounted chapter verse-count diffs vs `org` (2)

- `NUM 25`: `rsc` max=18, `org` max=19
- `REV 12`: `rsc` max=17, `org` max=18

### Dropped `org` verses in shifted chapters (1)

- `SNG 1` (org max=17): skipped org verse(s) `1`

## `rso`

### Uneven ranges (2)

- `PSA 86:0-1` -> `PSA 87:1` (source len=2, target len=1)
- `PSA 89:2-6` -> `PSA 90:1-6` (source len=5, target len=6)

### Source out of bounds (73)

- `2ES 7:106-140` -> `EZA 5:36-70` (scheme max=70; 35 invalid, e.g. `2ES 7:106, 2ES 7:107, 2ES 7:108, 2ES 7:109, 2ES 7:110`)
- `ESG 1:19-39` -> `ESG 1:2-22` (scheme max=22; 17 invalid, e.g. `ESG 1:23, ESG 1:24, ESG 1:25, ESG 1:26, ESG 1:27`)
- `ESG 3:16` -> `ESG 3:13c` (scheme max=15; 1 invalid, e.g. `ESG 3:16`)
- `ESG 3:17` -> `ESG 3:13d` (scheme max=15; 1 invalid, e.g. `ESG 3:17`)
- `ESG 3:18` -> `ESG 3:13e` (scheme max=15; 1 invalid, e.g. `ESG 3:18`)
- `ESG 3:19` -> `ESG 3:13f` (scheme max=15; 1 invalid, e.g. `ESG 3:19`)
- `ESG 3:20` -> `ESG 3:13g` (scheme max=15; 1 invalid, e.g. `ESG 3:20`)
- `ESG 3:21` -> `ESG 3:14` (scheme max=15; 1 invalid, e.g. `ESG 3:21`)
- `ESG 3:22` -> `ESG 3:15` (scheme max=15; 1 invalid, e.g. `ESG 3:22`)
- `ESG 4:18` -> `ESG 4:17a` (scheme max=17; 1 invalid, e.g. `ESG 4:18`)
- `ESG 4:19` -> `ESG 4:17b` (scheme max=17; 1 invalid, e.g. `ESG 4:19`)
- `ESG 4:20` -> `ESG 4:17c` (scheme max=17; 1 invalid, e.g. `ESG 4:20`)
- `ESG 4:21` -> `ESG 4:17c` (scheme max=17; 1 invalid, e.g. `ESG 4:21`)
- `ESG 4:22` -> `ESG 4:17d` (scheme max=17; 1 invalid, e.g. `ESG 4:22`)
- `ESG 4:23` -> `ESG 4:17d` (scheme max=17; 1 invalid, e.g. `ESG 4:23`)
- `ESG 4:24` -> `ESG 4:17e` (scheme max=17; 1 invalid, e.g. `ESG 4:24`)
- `ESG 4:25` -> `ESG 4:17f` (scheme max=17; 1 invalid, e.g. `ESG 4:25`)
- `ESG 4:26` -> `ESG 4:17g` (scheme max=17; 1 invalid, e.g. `ESG 4:26`)
- `ESG 4:27` -> `ESG 4:17h` (scheme max=17; 1 invalid, e.g. `ESG 4:27`)
- `ESG 4:28` -> `ESG 4:17i` (scheme max=17; 1 invalid, e.g. `ESG 4:28`)
- `ESG 4:29` -> `ESG 4:17k` (scheme max=17; 1 invalid, e.g. `ESG 4:29`)
- `ESG 4:30` -> `ESG 4:17k` (scheme max=17; 1 invalid, e.g. `ESG 4:30`)
- `ESG 4:31` -> `ESG 4:17k` (scheme max=17; 1 invalid, e.g. `ESG 4:31`)
- `ESG 4:32` -> `ESG 4:17l` (scheme max=17; 1 invalid, e.g. `ESG 4:32`)
- `ESG 4:33` -> `ESG 4:17m` (scheme max=17; 1 invalid, e.g. `ESG 4:33`)
- ... and 48 more.

### Target out of bounds (1)

- `DAN 3:24-90` -> `DAG 3:24-90` (org max=None; 67 invalid, e.g. `DAG 3:24, DAG 3:25, DAG 3:26, DAG 3:27, DAG 3:28`)

### Duplicate source references (6)

- `2ES 10:59`: `2ES 10:59 -> 2ES 10:59`; `2ES 10:1-60 -> EZA 8:1-60`
- `2ES 10:60`: `2ES 10:60 -> 2ES 10:59`; `2ES 10:1-60 -> EZA 8:1-60`
- `PSA 9:22`: `PSA 9:22 -> PSA 10:0`; `PSA 9:22-39 -> PSA 10:1-18`
- `PSA 86:2`: `PSA 86:2 -> PSA 87:1`; `PSA 86:2-7 -> PSA 87:2-7`
- `PSA 113:9`: `PSA 113:9 -> PSA 115:0`; `PSA 113:9-26 -> PSA 115:1-18`
- `PSA 114:8`: `PSA 114:0-8 -> PSA 116:0-8`; `PSA 114:8 -> PSA 116:9`

### Unaccounted chapter verse-count diffs vs `org` (67)

- `1ES 1`: `rso` max=58, `org` max=55
- `1ES 2`: `rso` max=31, `org` max=26
- `1ES 5`: `rso` max=70, `org` max=71
- `1ES 6`: `rso` max=34, `org` max=33
- `2MA 2`: `rso` max=33, `org` max=32
- `3MA 1`: `rso` max=25, `org` max=29
- `3MA 2`: `rso` max=24, `org` max=33
- `3MA 3`: `rso` max=22, `org` max=30
- `3MA 4`: `rso` max=16, `org` max=21
- `3MA 5`: `rso` max=36, `org` max=51
- `3MA 6`: `rso` max=37, `org` max=41
- `3MA 7`: `rso` max=20, `org` max=23
- `DAN 5`: `rso` max=31, `org` max=30
- `DAN 6`: `rso` max=28, `org` max=29
- `JOS 24`: `rso` max=36, `org` max=33
- `NUM 25`: `rso` max=18, `org` max=19
- `PRO 4`: `rso` max=29, `org` max=27
- `REV 12`: `rso` max=17, `org` max=18
- `SIR 4`: `rso` max=35, `org` max=31
- `SIR 5`: `rso` max=18, `org` max=15
- `SIR 7`: `rso` max=39, `org` max=36
- `SIR 8`: `rso` max=22, `org` max=19
- `SIR 9`: `rso` max=23, `org` max=18
- `SIR 10`: `rso` max=34, `org` max=31
- `SIR 13`: `rso` max=32, `org` max=26
- `SIR 16`: `rso` max=31, `org` max=30
- `SIR 17`: `rso` max=31, `org` max=32
- `SIR 19`: `rso` max=28, `org` max=30
- `SIR 21`: `rso` max=31, `org` max=28
- `SIR 22`: `rso` max=31, `org` max=27
- ... and 37 more.

### Dropped `org` verses in shifted chapters (3)

- `MAN 1` (org max=15): skipped org verse(s) `2, 3, 4, 12, 13, 14`
- `PSA 142` (org max=8): skipped org verse(s) `1`
- `SNG 1` (org max=17): skipped org verse(s) `1`

## `ethiopian_custom`

### Uneven ranges (4)

- `DAG 3:24-53` -> `S3Y 1:1-31` (source len=30, target len=31)
- `DAG 13:1-63` -> `SUS 1:63` (source len=63, target len=1)
- `DAG 14:1-42` -> `BEL 1:42` (source len=42, target len=1)
- `2CH 33:26-38` -> `MAN 1:1-15` (source len=13, target len=15)

### Source out of bounds (119)

- `EXO 21:16` -> `EXO 21:17` (scheme max=None; 1 invalid, e.g. `EXO 21:16`)
- `EXO 21:17` -> `EXO 21:16` (scheme max=None; 1 invalid, e.g. `EXO 21:17`)
- `ESG 2:1-23` -> `EST 2:1-23` (scheme max=15; 8 invalid, e.g. `ESG 2:16, ESG 2:17, ESG 2:18, ESG 2:19, ESG 2:20`)
- `ESG 4:1-17` -> `EST 4:1-17` (scheme max=14; 3 invalid, e.g. `ESG 4:15, ESG 4:16, ESG 4:17`)
- `ESG 6:1-14` -> `EST 6:1-14` (scheme max=3; 11 invalid, e.g. `ESG 6:4, ESG 6:5, ESG 6:6, ESG 6:7, ESG 6:8`)
- `ESG 7:1-10` -> `EST 7:1-10` (scheme max=1; 9 invalid, e.g. `ESG 7:2, ESG 7:3, ESG 7:4, ESG 7:5, ESG 7:6`)
- `ESG 8:1-17` -> `EST 8:1-17` (scheme max=None; 17 invalid, e.g. `ESG 8:1, ESG 8:2, ESG 8:3, ESG 8:4, ESG 8:5`)
- `ESG 9:1-32` -> `EST 9:1-32` (scheme max=None; 32 invalid, e.g. `ESG 9:1, ESG 9:2, ESG 9:3, ESG 9:4, ESG 9:5`)
- `ESG 10:1-3` -> `EST 10:1-3` (scheme max=None; 3 invalid, e.g. `ESG 10:1, ESG 10:2, ESG 10:3`)
- `PSA 9:22` -> `PSA 10:0` (scheme max=8; 1 invalid, e.g. `PSA 9:22`)
- `PSA 9:22-39` -> `PSA 10:1-18` (scheme max=8; 18 invalid, e.g. `PSA 9:22, PSA 9:23, PSA 9:24, PSA 9:25, PSA 9:26`)
- `PSA 10:0-7` -> `PSA 11:0-7` (scheme max=6; 1 invalid, e.g. `PSA 10:7`)
- `PSA 12:0-6` -> `PSA 13:0-6` (scheme max=5; 1 invalid, e.g. `PSA 12:6`)
- `PSA 16:0-15` -> `PSA 17:0-15` (scheme max=14; 1 invalid, e.g. `PSA 16:15`)
- `PSA 17:0-51` -> `PSA 18:0-51` (scheme max=9; 42 invalid, e.g. `PSA 17:10, PSA 17:11, PSA 17:12, PSA 17:13, PSA 17:14`)
- `PSA 18:0-15` -> `PSA 19:0-15` (scheme max=13; 2 invalid, e.g. `PSA 18:14, PSA 18:15`)
- `PSA 20:0-14` -> `PSA 21:0-14` (scheme max=6; 8 invalid, e.g. `PSA 20:7, PSA 20:8, PSA 20:9, PSA 20:10, PSA 20:11`)
- `PSA 21:0-32` -> `PSA 22:0-32` (scheme max=10; 22 invalid, e.g. `PSA 21:11, PSA 21:12, PSA 21:13, PSA 21:14, PSA 21:15`)
- `PSA 24:0-22` -> `PSA 25:0-22` (scheme max=14; 8 invalid, e.g. `PSA 24:15, PSA 24:16, PSA 24:17, PSA 24:18, PSA 24:19`)
- `PSA 25:0-12` -> `PSA 26:0-12` (scheme max=9; 3 invalid, e.g. `PSA 25:10, PSA 25:11, PSA 25:12`)
- `PSA 26:0-14` -> `PSA 27:0-14` (scheme max=11; 3 invalid, e.g. `PSA 26:12, PSA 26:13, PSA 26:14`)
- `PSA 29:0-13` -> `PSA 30:0-13` (scheme max=11; 2 invalid, e.g. `PSA 29:12, PSA 29:13`)
- `PSA 30:0-25` -> `PSA 31:0-25` (scheme max=22; 3 invalid, e.g. `PSA 30:23, PSA 30:24, PSA 30:25`)
- `PSA 32:0-22` -> `PSA 33:0-22` (scheme max=12; 10 invalid, e.g. `PSA 32:13, PSA 32:14, PSA 32:15, PSA 32:16, PSA 32:17`)
- `PSA 34:0-28` -> `PSA 35:0-28` (scheme max=22; 6 invalid, e.g. `PSA 34:23, PSA 34:24, PSA 34:25, PSA 34:26, PSA 34:27`)
- ... and 94 more.

### Target out of bounds (2)

- `DAG 5:1-31` -> `DAN 5:1-31` (org max=30; 1 invalid, e.g. `DAN 5:31`)
- `DAG 3:60-90` -> `S3Y 1:38-68` (org max=67; 1 invalid, e.g. `S3Y 1:68`)

### Duplicate source references (2)

- `PSA 9:22`: `PSA 9:22 -> PSA 10:0`; `PSA 9:22-39 -> PSA 10:1-18`
- `PSA 113:9`: `PSA 113:9 -> PSA 115:0`; `PSA 113:9-26 -> PSA 115:1-18`

### Unaccounted chapter verse-count diffs vs `org` (303)

- `1KI 1`: `ethiopian_custom` max=19, `org` max=53
- `1KI 2`: `ethiopian_custom` max=36, `org` max=46
- `1KI 3`: `ethiopian_custom` max=50, `org` max=28
- `1KI 4`: `ethiopian_custom` max=None, `org` max=20
- `1KI 5`: `ethiopian_custom` max=None, `org` max=32
- `1KI 6`: `ethiopian_custom` max=None, `org` max=38
- `1KI 7`: `ethiopian_custom` max=None, `org` max=51
- `1KI 8`: `ethiopian_custom` max=None, `org` max=66
- `1KI 9`: `ethiopian_custom` max=None, `org` max=28
- `1KI 10`: `ethiopian_custom` max=None, `org` max=29
- `1KI 11`: `ethiopian_custom` max=None, `org` max=43
- `1KI 12`: `ethiopian_custom` max=None, `org` max=33
- `1KI 13`: `ethiopian_custom` max=None, `org` max=34
- `1KI 14`: `ethiopian_custom` max=None, `org` max=31
- `1KI 15`: `ethiopian_custom` max=None, `org` max=34
- `1KI 16`: `ethiopian_custom` max=None, `org` max=34
- `1KI 17`: `ethiopian_custom` max=None, `org` max=24
- `1KI 18`: `ethiopian_custom` max=None, `org` max=46
- `1KI 19`: `ethiopian_custom` max=None, `org` max=21
- `1KI 20`: `ethiopian_custom` max=None, `org` max=43
- `1KI 21`: `ethiopian_custom` max=None, `org` max=29
- `1KI 22`: `ethiopian_custom` max=None, `org` max=54
- `1SA 1`: `ethiopian_custom` max=54, `org` max=28
- `1SA 2`: `ethiopian_custom` max=29, `org` max=36
- `1SA 3`: `ethiopian_custom` max=None, `org` max=21
- `1SA 4`: `ethiopian_custom` max=None, `org` max=22
- `1SA 5`: `ethiopian_custom` max=None, `org` max=12
- `1SA 6`: `ethiopian_custom` max=None, `org` max=21
- `1SA 7`: `ethiopian_custom` max=None, `org` max=17
- `1SA 8`: `ethiopian_custom` max=None, `org` max=22
- ... and 273 more.

### Dropped `org` verses in shifted chapters (2)

- `JER 25` (org max=38): skipped org verse(s) `14`
- `JER 39` (org max=18): skipped org verse(s) `4, 5, 6, 7, 8, 9, 10, 11, 12, 13`
