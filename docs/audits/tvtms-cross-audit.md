# STEPBible TVTMS cross-audit against Copenhagen Alliance

Generated on 2026-12-24 by `tools/audit_tvtms.py` from STEPBible TVTMS at `5de0a47f35f0fc13dfe1430d104e5db8a4285f9c` (CC BY 4.0) and `nida-institute/versification` at `519af776ab65d89a51e37f750779250f940459ef` (`eng.json`).

## TVTMS corpus overview

- Expanded table rows parsed: **22,874**
- Distinct tradition tags: **46**
- Top traditions: `Latin` (8,240), `Greek` (7,729), `Eng-KJV` (7,141), `Hebrew` (5,031), `GrkTitleSeparate` (1,728), `Greek2` (895), `GreekUndivided` (794), `Bulgarian` (579), `Latin2` (328), `GreekIntegrated` (291), `EngTitleSeparate` (237), `NRSV` (231)
- Top actions: `Renumber verse` (9,785), `Keep verse` (8,383), `Renumber verse*` (2,030), `Concatenation` (664), `DividedPrev verse` (589), `MergedPrev verse` (404), `IfEmpty verse` (254), `Renumber title` (248)

## Hebrew (MT) <-> English cross-check (`TVTMS` vs Copenhagen Alliance `eng.json`)

| Comparison bucket | Count |
|---|---:|
| Exact verse-level agreement | 2,023 |
| Multi-verse split in TVTMS (1:N not expressible in `.vrs`) | 4 |
| Direct disagreements | 1 |
| Present in TVTMS Hebrew, missing from CA `eng.json` | 11 |
| Present in CA `eng.json` (66-book), absent from TVTMS Hebrew | 3 |

### One-to-many splits in TVTMS vs single mapping in CA `eng.json`

- `PSA 51:0` -> TVTMS: `PSA 51:1`, `PSA 51:2` | CA `eng.json`: `PSA 51:2`
- `PSA 52:0` -> TVTMS: `PSA 52:1`, `PSA 52:2` | CA `eng.json`: `PSA 52:2`
- `PSA 54:0` -> TVTMS: `PSA 54:1`, `PSA 54:2` | CA `eng.json`: `PSA 54:2`
- `PSA 60:0` -> TVTMS: `PSA 60:1`, `PSA 60:2` | CA `eng.json`: `PSA 60:2`

### Direct disagreements (1)

- `PSA 13:5`: TVTMS=`PSA 13:6a` vs CA `eng.json`=`PSA 13:6`

### Present in TVTMS Hebrew, missing from CA `eng.json` (11)

- `1CH 12:4a` -> `1CH 12:4`
- `1CH 12:4b` -> `1CH 12:5`
- `1KI 22:43a` -> `1KI 22:43`
- `1KI 22:43b` -> `1KI 22:44`
- `1SA 20:42a` -> `1SA 20:42`
- `1SA 20:42b` -> `1SA 21:1`
- `ISA 63:19` -> `ISA 63:19a`
- `ISA 64:1` -> `ISA 63:19b`
- `NUM 26:1a` -> `NUM 25:19`
- `NUM 26:1b` -> `NUM 26:1`
- `PSA 13:6` -> `PSA 13:6b`

### Present in CA `eng.json` (66-book), absent from TVTMS Hebrew (3)

- `1CH 12:4` -> `1CH 12:5`
- `1KI 22:43` -> `1KI 22:44`
- `1SA 20:42` -> `1SA 21:1`

### Key New Testament Greek/NRSV vs English-KJV mappings in TVTMS

Copenhagen Alliance `eng.json` has zero New Testament `mappedVerses` entries; TVTMS records these explicitly:

- `Latin+Greek`: `Act.19:40` -> `Act.19:40-41` (`Concatenation`)
- `Latin+Greek`: `Act.19:40!a` -> `Act.19:40` (`Keep verse`)
- `Latin+Greek`: `Act.19:40!b` -> `Act.19:41` (`MergedPrev verse`)
- `Eng-KJV+Greek`: `Rom.14:22` -> `Rom.14:22` (`Keep verse`)
- `Eng-KJV+Greek`: `Rom.14:23` -> `Rom.14:23` (`Keep verse`)
- `Eng-KJV+Greek`: `Rom.16:25` -> `Rom.16:25` (`Keep verse`)
- `Eng-KJV+Greek`: `Rom.16:26` -> `Rom.16:26` (`Keep verse`)
- `Eng-KJV+Greek`: `Rom.16:27` -> `Rom.16:27` (`Keep verse`)
- `Greek+NRSV`: `2Co.13:12` -> `2Co.13:12-13` (`Concatenation`)
- `Greek+NRSV`: `2Co.13:12!a` -> `2Co.13:12` (`Keep verse`)
- `Greek+NRSV`: `2Co.13:12!b` -> `2Co.13:13` (`MergedPrev verse`)
- `Greek+NRSV`: `2Co.13:13` -> `2Co.13:14` (`Renumber verse`)
- `Greek`: `3Jn.1:14-15` -> `3Jn.1:14` (`Concatenation`)
- `Greek`: `3Jn.1:14` -> `3Jn.1:14!a` (`Renumber verse`)
- `Greek`: `3Jn.1:15` -> `3Jn.1:14!b` (`DividedPrev verse`)
- `English2+Latin+Greek`: `Rev.12:17` -> `Rev.12:17` (`Keep verse`)
- `English2+Latin+Greek`: `Rev.12:18; 13:1` -> `Rev.13:1` (`Concatenation`)
- `English2+Latin+Greek`: `Rev.12:18` -> `Rev.13:1!a` (`Renumber verse`)
- `English2+Latin+Greek`: `Rev.13:1` -> `Rev.13:1!b` (`MergedNext verse`)
