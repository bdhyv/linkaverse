# Ethiopian custom scheme source bounds

Checked 2026-12-01. The raw JSON audit flagged 119 of 217 rules for source bounds. All 119 come from five books. The VRS file instructs the operator to start from Original and labels each changed chapter explicitly. For example, the Exodus values 21, 27 and 23 apply to chapters 37, 38 and 39. The JSON retained those values in order, so reading them as chapters 1–3 misplaces all three. [Versioned VRS source](https://github.com/ubsicap/versification_json/blob/0833abd5252e810fc76e80919a3109ed9c9cc3ae/examples/ethiopian_custom.vrs) · [Raw audit](copenhagen-alliance-audit.md)

The patch reconstructs only the five affected chapter tables. For each book, start with the Original chapter array, verify the VRS values in file order match the entire raw custom JSON array, then apply each value at its VRS chapter number. The result is a numbering table. It supplies no independent evidence for semantic verse equivalence. [Structural patch](../../data/patches/ethiopian_custom/sparse-chapter-maxima.json)

After rechecking every rule, 88 of the original 119 fit the restored source bounds and 31 still exceed them. The restored tables expose 27 additional source conflicts. The tables below retain each finding. A dash means the chapter is absent from the respective count table.

## Four unequal ranges

| Source | Original target | Source / target lengths | Disposition |
| --- | --- | --- | --- |
| `DAG 3:24-53` | `S3Y 1:1-31` | 30 / 31 | Unequal multi-verse spans. Endpoint lengths alone cannot assign the extra target verse. |
| `DAG 13:1-63` | `SUS 1:63` | 63 / 1 | Both Ethiopian source files name the last target verse alone. The English table gives a full target span. An Ethiopian-specific alignment is needed before changing the target. |
| `DAG 14:1-42` | `BEL 1:42` | 42 / 1 | Both Ethiopian source files name the last target verse alone. The English table gives a full target span. The endpoint could be truncated. |
| `2CH 33:26-38` | `MAN 1:1-15` | 13 / 15 | The VRS explicitly locates the Prayer of Manasseh here. It gives no internal 13-to-15 partition. |

These four mappings remain upstream claims. Individual verse correspondences for the unequal ranges are unresolved. The two raw target-bound violations also remain. This audit does not alter mapping endpoints.

## Original source-bound findings

| Source | Target | Raw maximum | Restored maximum | Out-of-bounds source verses after patch |
| --- | --- | ---: | ---: | ---: |
| `EXO 21:16` | `EXO 21:17` | — | 37 | 0 |
| `EXO 21:17` | `EXO 21:16` | — | 37 | 0 |
| `ESG 2:1-23` | `EST 2:1-23` | 15 | 23 | 0 |
| `ESG 4:1-17` | `EST 4:1-17` | 14 | 17 | 0 |
| `ESG 6:1-14` | `EST 6:1-14` | 3 | 14 | 0 |
| `ESG 7:1-10` | `EST 7:1-10` | 1 | 10 | 0 |
| `ESG 8:1-17` | `EST 8:1-17` | — | 17 | 0 |
| `ESG 9:1-32` | `EST 9:1-32` | — | 32 | 0 |
| `ESG 10:1-3` | `EST 10:1-3` | — | 3 | 0 |
| `PSA 9:22` | `PSA 10:0` | 8 | 38 | 0 |
| `PSA 9:22-39` | `PSA 10:1-18` | 8 | 38 | 1 |
| `PSA 10:0-7` | `PSA 11:0-7` | 6 | 7 | 0 |
| `PSA 12:0-6` | `PSA 13:0-6` | 5 | 6 | 0 |
| `PSA 16:0-15` | `PSA 17:0-15` | 14 | 15 | 0 |
| `PSA 17:0-51` | `PSA 18:0-51` | 9 | 50 | 1 |
| `PSA 18:0-15` | `PSA 19:0-15` | 13 | 14 | 1 |
| `PSA 20:0-14` | `PSA 21:0-14` | 6 | 13 | 1 |
| `PSA 21:0-32` | `PSA 22:0-32` | 10 | 31 | 1 |
| `PSA 24:0-22` | `PSA 25:0-22` | 14 | 22 | 0 |
| `PSA 25:0-12` | `PSA 26:0-12` | 9 | 12 | 0 |
| `PSA 26:0-14` | `PSA 27:0-14` | 11 | 14 | 0 |
| `PSA 29:0-13` | `PSA 30:0-13` | 11 | 12 | 1 |
| `PSA 30:0-25` | `PSA 31:0-25` | 22 | 24 | 1 |
| `PSA 32:0-22` | `PSA 33:0-22` | 12 | 22 | 0 |
| `PSA 34:0-28` | `PSA 35:0-28` | 22 | 28 | 0 |
| `PSA 36:0-40` | `PSA 37:0-40` | 17 | 40 | 0 |
| `PSA 37:0-23` | `PSA 38:0-23` | 13 | 22 | 1 |
| `PSA 38:0-14` | `PSA 39:0-14` | 11 | 13 | 1 |
| `PSA 39:0-18` | `PSA 40:0-18` | 5 | 17 | 1 |
| `PSA 43:0-27` | `PSA 44:0-27` | 9 | 26 | 1 |
| `PSA 44:0-18` | `PSA 45:0-18` | 14 | 17 | 1 |
| `PSA 48:0-21` | `PSA 49:0-21` | 9 | 20 | 1 |
| `PSA 49:0-23` | `PSA 50:0-23` | 6 | 23 | 0 |
| `PSA 54:0-24` | `PSA 55:0-24` | 17 | 23 | 1 |
| `PSA 55:0-14` | `PSA 56:0-14` | 12 | 13 | 1 |
| `PSA 56:0-12` | `PSA 57:0-12` | 8 | 11 | 1 |
| `PSA 58:0-18` | `PSA 59:0-18` | 11 | 17 | 1 |
| `PSA 59:0-14` | `PSA 60:0-14` | 10 | 12 | 2 |
| `PSA 62:0-12` | `PSA 63:0-12` | 7 | 11 | 1 |
| `PSA 64:0-14` | `PSA 65:0-14` | 5 | 13 | 1 |
| `PSA 67:0-36` | `PSA 68:0-36` | 28 | 35 | 1 |
| `PSA 68:0-37` | `PSA 69:0-37` | 23 | 36 | 1 |
| `PSA 70:0-24` | `PSA 71:0-24` | 12 | 24 | 0 |
| `PSA 73:0-23` | `PSA 74:0-23` | 13 | 23 | 0 |
| `PSA 76:0-21` | `PSA 77:0-21` | 8 | 20 | 1 |
| `PSA 77:0-72` | `PSA 78:0-72` | 18 | 72 | 0 |
| `PSA 78:0-13` | `PSA 79:0-13` | 12 | 13 | 0 |
| `PSA 79:0-20` | `PSA 80:0-20` | 17 | 19 | 1 |
| `PSA 80:0-17` | `PSA 81:0-17` | 7 | 16 | 1 |
| `PSA 85:0-17` | `PSA 86:0-17` | 15 | 17 | 0 |
| `PSA 86:0-7` | `PSA 87:0-7` | 5 | 7 | 0 |
| `PSA 88:0-53` | `PSA 89:0-53` | 11 | 52 | 1 |
| `PSA 89:0-17` | `PSA 90:0-17` | 13 | 17 | 0 |
| `PSA 90:0-16` | `PSA 91:0-16` | 12 | 16 | 0 |
| `PSA 91:0-16` | `PSA 92:0-16` | 9 | 15 | 1 |
| `PSA 93:0-23` | `PSA 94:0-23` | 8 | 23 | 0 |
| `PSA 102:0-22` | `PSA 103:0-22` | 7 | 22 | 0 |
| `PSA 103:0-35` | `PSA 104:0-35` | 10 | 35 | 0 |
| `PSA 104:0-45` | `PSA 105:0-45` | 9 | 45 | 0 |
| `PSA 105:0-48` | `PSA 106:0-48` | 26 | 48 | 0 |
| `PSA 106:0-43` | `PSA 107:0-43` | 9 | 43 | 0 |
| `PSA 107:0-14` | `PSA 108:0-14` | 10 | 13 | 1 |
| `PSA 108:0-31` | `PSA 109:0-31` | 6 | 31 | 0 |
| `PSA 111:0-10` | `PSA 112:0-10` | 7 | 10 | 0 |
| `PSA 112:0-9` | `PSA 113:0-9` | 8 | 9 | 0 |
| `PSA 113:9-26` | `PSA 115:1-18` | 9 | 26 | 0 |
| `PSA 114:0-9` | `PSA 116:0-9` | 4 | 9 | 0 |
| `PSA 117:0-29` | `PSA 118:0-29` | 6 | 29 | 0 |
| `PSA 118:0-176` | `PSA 119:0-176` | 5 | 176 | 0 |
| `PSA 119:0-7` | `PSA 120:0-7` | 6 | 7 | 0 |
| `PSA 121:0-9` | `PSA 122:0-9` | 3 | 9 | 0 |
| `PSA 123:0-8` | `PSA 124:0-8` | 3 | 8 | 0 |
| `PSA 131:0-18` | `PSA 132:0-18` | 7 | 18 | 0 |
| `PSA 135:0-26` | `PSA 136:0-26` | 10 | 25 | 1 |
| `PSA 138:0-24` | `PSA 139:0-24` | 7 | 24 | 0 |
| `PSA 139:0-14` | `PSA 140:0-14` | — | 13 | 1 |
| `PSA 140:0-10` | `PSA 141:0-10` | — | 10 | 0 |
| `PSA 141:0-8` | `PSA 142:0-8` | — | 7 | 1 |
| `PSA 142:0-12` | `PSA 143:0-12` | — | 12 | 0 |
| `PSA 143:0-15` | `PSA 144:0-15` | — | 15 | 0 |
| `PSA 144:0-21` | `PSA 145:0-21` | — | 21 | 0 |
| `PSA 145:0-10` | `PSA 146:0-10` | — | 10 | 0 |
| `PSA 146:0-11` | `PSA 147:0-11` | — | 11 | 0 |
| `PSA 147:0` | `PSA 147:12` | — | 9 | 0 |
| `PSA 147:1-9` | `PSA 147:12-20` | — | 9 | 0 |
| `PSA 151:0-7` | `PS2 1:0-7` | — | 7 | 0 |
| `JER 26:1-28` | `JER 46:1-28` | — | 28 | 0 |
| `JER 27:1-46` | `JER 50:1-46` | — | 46 | 0 |
| `JER 28:1-64` | `JER 51:1-64` | — | 64 | 0 |
| `JER 29:1-7` | `JER 47:1-7` | — | 7 | 0 |
| `JER 30:1-16` | `JER 49:7-22` | — | 33 | 0 |
| `JER 30:17-22` | `JER 49:1-6` | — | 33 | 0 |
| `JER 30:23-28` | `JER 49:28-33` | — | 33 | 0 |
| `JER 30:29-33` | `JER 49:23-27` | — | 33 | 0 |
| `JER 31:1-44` | `JER 48:1-44` | — | 44 | 0 |
| `JER 32:13` | `JER 25:13` | — | 38 | 0 |
| `JER 32:15-38` | `JER 25:15-38` | — | 38 | 0 |
| `JER 33:1-24` | `JER 26:1-24` | — | 24 | 0 |
| `JER 34:1-22` | `JER 27:1-22` | — | 22 | 0 |
| `JER 35:1-17` | `JER 28:1-17` | — | 17 | 0 |
| `JER 36:1-32` | `JER 29:1-32` | — | 32 | 0 |
| `JER 37:1-24` | `JER 30:1-24` | — | 24 | 0 |
| `JER 38:1-40` | `JER 31:1-40` | — | 40 | 0 |
| `JER 39:1-44` | `JER 32:1-44` | — | 44 | 0 |
| `JER 40:1-13` | `JER 33:1-13` | — | 13 | 0 |
| `JER 41:1-22` | `JER 34:1-22` | — | 22 | 0 |
| `JER 42:1-19` | `JER 35:1-19` | — | 19 | 0 |
| `JER 43:1-32` | `JER 36:1-32` | — | 32 | 0 |
| `JER 44:1-21` | `JER 37:1-21` | — | 21 | 0 |
| `JER 45:1-28` | `JER 38:1-28` | — | 28 | 0 |
| `JER 46:1-3` | `JER 39:1-3` | — | 18 | 0 |
| `JER 46:14-18` | `JER 39:14-18` | — | 18 | 0 |
| `JER 47:1-16` | `JER 40:1-16` | — | 16 | 0 |
| `JER 48:1-18` | `JER 41:1-18` | — | 18 | 0 |
| `JER 49:1-22` | `JER 42:1-22` | — | 22 | 0 |
| `JER 50:1-13` | `JER 43:1-13` | — | 13 | 0 |
| `JER 51:1-30` | `JER 44:1-30` | — | 35 | 0 |
| `JER 51:31-35` | `JER 45:1-5` | — | 35 | 0 |
| `2CH 33:26-38` | `MAN 1:1-15` | — | 38 | 0 |

## Additional source conflicts after restoring chapter labels

| Source | Target | Raw maximum | Restored maximum | Out-of-bounds source verses after patch |
| --- | --- | ---: | ---: | ---: |
| `PSA 11:0-9` | `PSA 12:0-9` | 10 | 8 | 1 |
| `PSA 19:0-10` | `PSA 20:0-10` | 31 | 9 | 1 |
| `PSA 33:0-23` | `PSA 34:0-23` | 40 | 22 | 1 |
| `PSA 35:0-13` | `PSA 36:0-13` | 13 | 12 | 1 |
| `PSA 40:0-14` | `PSA 41:0-14` | 26 | 13 | 1 |
| `PSA 41:0-12` | `PSA 42:0-12` | 17 | 11 | 1 |
| `PSA 45:0-12` | `PSA 46:0-12` | 20 | 11 | 1 |
| `PSA 46:0-10` | `PSA 47:0-10` | 23 | 9 | 1 |
| `PSA 47:0-15` | `PSA 48:0-15` | 19 | 14 | 1 |
| `PSA 50:0-21` | `PSA 51:0-21` | 23 | 19 | 2 |
| `PSA 51:0-11` | `PSA 52:0-11` | 13 | 9 | 2 |
| `PSA 52:0-7` | `PSA 53:0-7` | 11 | 6 | 1 |
| `PSA 53:0-9` | `PSA 54:0-9` | 11 | 7 | 2 |
| `PSA 57:0-12` | `PSA 58:0-12` | 12 | 11 | 1 |
| `PSA 60:0-9` | `PSA 61:0-9` | 13 | 8 | 1 |
| `PSA 61:0-13` | `PSA 62:0-13` | 20 | 12 | 1 |
| `PSA 63:0-11` | `PSA 64:0-11` | 35 | 10 | 1 |
| `PSA 66:0-8` | `PSA 67:0-8` | 19 | 7 | 1 |
| `PSA 69:0-6` | `PSA 70:0-6` | 10 | 5 | 1 |
| `PSA 71:0-20` | `PSA 72:0-20` | 20 | 19 | 1 |
| `PSA 74:0-11` | `PSA 75:0-11` | 19 | 10 | 1 |
| `PSA 75:0-13` | `PSA 76:0-13` | 16 | 12 | 1 |
| `PSA 82:0-19` | `PSA 83:0-19` | 52 | 18 | 1 |
| `PSA 83:0-13` | `PSA 84:0-13` | 17 | 12 | 1 |
| `PSA 84:0-14` | `PSA 85:0-14` | 16 | 13 | 1 |
| `PSA 87:0-19` | `PSA 88:0-19` | 23 | 18 | 1 |
| `PSA 101:0-29` | `PSA 102:0-29` | 31 | 28 | 1 |

## Resolution update (2026-12-04)

Subsequent scheme patches resolved all remaining `ethiopian_custom` round-trip and source-bound defects:

- **Superscriptions and dropped VRS lines:** Restored trailing-space/tab dropped rules (`DAG 11:1-45`, `PSA 115:1-10 -> 116:10-19`), aligned `PSA 13` Romans-3 catena (`data/patches/ethiopian_custom/psa-115-and-13-catena.json`), and repaired unequal `DAG 3:24-53`, `DAG 13`, `DAG 14`, and `2CH 33:26-38` ranges.
- **`PSA 116` clerical typo (`6 -> 2`):** Primary Ge'ez and EOTC witnesses unanimously confirm Psalm 116 (= MT 117) has 2 verses: Bible Society of Ethiopia 2000 E.C. (2007 A.D.) Amharic 81-book Bible (YouVersion ID 3200, matching every genuine EOTC chapter divergence in `ethiopian_custom.vrs`), Hiob Ludolf (1701) *Psalterium Davidis Aethiopice et Latine*, Ge'ez *Mazmura Dawit*, STEPBible TVTMS, and line 225 of `ethiopian_custom.vrs` itself (`PSA 116:0-2 = PSA 117:0-2`). Corrected in `data/patches/ethiopian_custom/sparse-chapter-maxima.json`, closing `data/disputes/ethiopian_custom/PSA-invariants.json` (`9 -> 2 -> 0` findings).
- **`EZA 1-12` hub alignment:** Mapped `EZA 1-12 <-> org 2ES 3-14` (`data/patches/ethiopian_custom/eza-to-2es-alignment.json`), an exact 715-verse bijection connecting Ethiopic Apocalypse of Ezra cleanly to `org`, `eng`, `vul`, `lxx`, and `rso`.
- **Current status:** `ethiopian_custom` passes `tools/check_invariants.py` with **0 round-trip failures** and **0 declared bijection failures**; remaining target-order alerts are documented ancient transpositions (`DAG 3`, `EXO 21:16-17`, `JER` Oracles Against the Nations).
