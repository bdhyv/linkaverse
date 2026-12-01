# Ezekiel 2, Isaiah 20 and Psalm 125

On 2026-12-01 two independent workers compared the complete numbered chapters fetched from the YouVersion Platform. Each used chapter pilot rubric v2, checked both ends of the alignment and compared the neighboring verse meanings. The adjudicator returned `tier_1_llm_verified` consensus for all 30 source markers. Each worker marked both checks verified for every row.

| Source edition | Anchor | Alignment |
|---|---|---|
| Het Boek, Ezekiel 2 | ASV, Ezekiel 2 | 1–8 correspond individually. The printed 9–10 marker covers ASV 9 and 10. |
| Japanese Living Bible, Ezekiel 2 | ASV, Ezekiel 2 | 1–8 correspond individually. The printed 9–10 marker covers ASV 9 and 10. |
| Japanese Living Bible, Isaiah 20 | ASV, Isaiah 20 | 1–4 correspond individually. The printed 5–6 marker covers ASV 5 and 6. |
| Catholic Public Domain Version, Psalm 125 | Vulgata latina, Psalm 125 | 1–5 correspond individually. CPDV 6 and 7 cover the first and second parts of Latin 6 respectively. |

For each printed bridge, the index supplied the first number and the HTML `ev` attribute supplied the endpoint. To reproduce the Dutch and Japanese fingerprints, start with each live index, retain the [previous Ruth 4 endpoint](yvp-ruth-4-bridges.md), then apply the endpoints above. The English Standard and Original tables agree with the ASV coordinates throughout these two chapters. The Latin witness has six verses, uses the Vulgate base, and has no Psalm 125 profile override. The suffixes 6a and 6b identify the verified structural division inside its last numbered verse.

[Het Boek](https://www.bible.com/versions/75) · [Japanese Living Bible](https://www.bible.com/versions/83) · [American Standard Version](https://www.bible.com/versions/12) · [Catholic Public Domain Version](https://www.bible.com/versions/42) · [Vulgata latina](https://www.bible.com/versions/823)

## Verification evidence

Each score sequence follows the printed source markers in reading order. The packet digest includes the witness texts, structure flag, edition IDs and rubric.

| Edition and chapter | Packet SHA-256 | Worker A confidence | Worker B confidence |
|---|---|---|---|
| yvp-75-htb · EZK 2 | a466b0c895ab7733aa2726874d6c2f01d06d5788c85e5f7c88e99c8044e92713 | 99, 99, 99, 99, 99, 99, 99, 99, 98 | 100, 99, 100, 99, 100, 99, 100, 100, 100 |
| yvp-83-jcb · EZK 2 | a28f560922d5662e0132183719209ff45b2eb784b7871a43cca7ba28da66e902 | 99, 99, 99, 99, 99, 99, 99, 99, 98 | 100, 99, 100, 99, 100, 99, 99, 100, 100 |
| yvp-83-jcb · ISA 20 | b7e811233a4e74d521f0d84d88534dfb74337dfeb0f5a95021775f3950d568af | 99, 99, 99, 99, 98 | 100, 99, 100, 100, 99 |
| yvp-42-cpdv · PSA 125 | 308717b3750346bd904e71b6b3ef7183c6968c8a3a292ac9dad1ec2ef4bf3e11 | 99, 99, 99, 99, 99, 99, 99 | 100, 100, 100, 100, 100, 100, 100 |
