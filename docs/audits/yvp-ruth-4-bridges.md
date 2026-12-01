# Ruth 4 in Het Boek and the Japanese Living Bible

On 2026-12-01 two independent workers compared every rendered marker in each edition with the 22 numbered ASV verses. Each anchor verse was covered exactly once and in order. The chapter pilot returned `tier_1_llm_verified` for all 18 Dutch markers and all 17 Japanese markers. ASV, English Standard and Original use the same Ruth 4 coordinates. [Het Boek (75)](https://www.bible.com/versions/75) · [Japanese Living Bible (83)](https://www.bible.com/versions/83) · [ASV (12)](https://www.bible.com/versions/12)

| Edition | Individually numbered verses | Joined verse markers in the chapter HTML | Highest covered verse |
| --- | --- | --- | ---: |
| Het Boek | 1–17 | 18–22 | 22 |
| Japanese Living Bible | 1–15 | 16–17 and 18–22 | 22 |

Both Platform indexes end with marker ID 18. The Dutch index lists 1–18, and the Japanese index lists 1–16 and 18. The chapter HTML supplies the end of each joined range. The profiles retain these ranges as bridges, so a link to verse 22 opens the printed range 18–22. The base schemes already end Ruth 4 at 22, allowing both profiles to inherit the correct maximum. [Dutch index](https://api.youversion.com/v1/bibles/75/index) · [Japanese index](https://api.youversion.com/v1/bibles/83/index)

To reproduce each fingerprint, parse the edition’s Platform index with `parse_index_structure`, set the fourth chapter maximum in `RUT` to the observed endpoint 22, and run `compute_fingerprint` on the resulting full table. For adjudication, pass the chapter runner this structure, the observed bridges and the ASV Ruth 4 anchor. The packet IDs below identify the comparison inputs.

| Edition | Chapter packet ID |
| --- | --- |
| Het Boek | `91b436e0221969b3afb3e78d8a634c8c63dc17b9c8f398cc001bbc69916bae23` |
| Japanese Living Bible | `8d24ae6fbd39f081e9d9be2a687497c0a442126558649c2a7a9ac28a168eb780` |
