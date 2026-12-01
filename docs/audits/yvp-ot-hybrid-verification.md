# YouVersion Platform OT hybrid boundary verification

Live HTML-marker verification of closed multi-chapter Old Testament boundary groups across all extracted YouVersion Platform profiles (`tools/yvp/verify_ot_hybrids.py`).

## Summary

- Candidate profiles scanned: **33**
- Profiles updated with verified OT `mappingOverrides`: **33**
- Multi-chapter OT boundary groups verified live (contiguous `1..N`, zero `ev` bridges): **249**
- Candidate groups rejected (bridges, gaps, or HTTP errors): **20**
- Total `mappingOverrides` rules added: **520**
- Zero Scripture text persisted; verification inspects only `<span class="yv-v">` structural markers in memory.

## Verified profiles

| Profile | Lang | Base | Verified groups | Rules added | Rejected |
| --- | --- | --- | ---: | ---: | ---: |
| `yvp-44-ces1613` | `cs` | `org` | 30 | 62 | 0 |
| `yvp-1111-skb` | `sv` | `org` | 29 | 60 | 0 |
| `yvp-131-ost` | `fr` | `org` | 29 | 58 | 0 |
| `yvp-916-nub` | `sv` | `org` | 29 | 60 | 0 |
| `yvp-1573-bbb` | `be` | `org` | 25 | 52 | 0 |
| `yvp-49-da1871` | `da` | `org` | 21 | 43 | 2 |
| `yvp-93-lsg` | `fr` | `org` | 17 | 34 | 0 |
| `yvp-3881-snpd4` | `pl` | `org` | 9 | 19 | 0 |
| `yvp-2095-snp` | `pl` | `org` | 8 | 17 | 0 |
| `yvp-75-htb` | `nl` | `org` | 7 | 14 | 17 |
| `yvp-188-ukrk` | `uk` | `eng` | 6 | 12 | 0 |
| `yvp-2163-enggnv` | `en` | `eng` | 5 | 10 | 0 |
| `yvp-54-db1885` | `it` | `eng` | 5 | 12 | 0 |
| `yvp-2165-srp1865` | `sr` | `eng` | 3 | 8 | 0 |
| `yvp-2333-mal10ro` | `ml` | `eng` | 3 | 6 | 0 |
| `yvp-2639-ptu` | `ptu` | `org` | 3 | 6 | 1 |
| `yvp-1969-nstl` | `sr` | `eng` | 2 | 6 | 0 |
| `yvp-1970-nst` | `sr` | `eng` | 2 | 6 | 0 |
| `yvp-7-albb` | `sq` | `eng` | 2 | 6 | 0 |
| `yvp-1465-ses` | `ses` | `org` | 1 | 2 | 0 |
| `yvp-1657-cmol` | `cmo` | `eng` | 1 | 2 | 0 |
| `yvp-1728-dyu` | `dyu` | `org` | 1 | 2 | 0 |
| `yvp-1758-cmok` | `cmo` | `eng` | 1 | 2 | 0 |
| `yvp-2200-deutkw` | `de` | `org` | 1 | 2 | 0 |
| `yvp-2351-elbbk` | `de` | `org` | 1 | 2 | 0 |
| `yvp-2355-flr` | `flr` | `org` | 1 | 2 | 0 |
| `yvp-2545-brb` | `brb` | `eng` | 1 | 2 | 0 |
| `yvp-2573-mvp` | `mvp` | `eng` | 1 | 2 | 0 |
| `yvp-2718-tpu` | `tpu` | `eng` | 1 | 2 | 0 |
| `yvp-2990-sev` | `sev` | `org` | 1 | 2 | 0 |
| `yvp-3295-knt` | `kdt` | `eng` | 1 | 2 | 0 |
| `yvp-3953-mkongobu` | `shr` | `org` | 1 | 2 | 0 |
| `yvp-96-mg1865` | `mg` | `eng` | 1 | 3 | 0 |

## Rejected candidate groups (kept unmapped for manual review)

| Profile | Group | Diagnostic |
| --- | --- | --- |
| `yvp-2639-ptu` | `GEN 31-32` | `GEN.31:has_bridges(17-18)` |
| `yvp-49-da1871` | `HOS 1-2` | `HOS.1:ok(1..11); HOS.2:marker_mismatch(missing=[1],extra=[])` |
| `yvp-49-da1871` | `ISA 8-9` | `ISA.8:ok(1..22); ISA.9:marker_mismatch(missing=[1],extra=[])` |
| `yvp-75-htb` | `1CH 5-6` | `1CH.5:has_bridges(7-8)` |
| `yvp-75-htb` | `1KI 4-5` | `1KI.4:has_bridges(8-19)` |
| `yvp-75-htb` | `2CH 1-2` | `2CH.1:has_bridges(2-3,5-6)` |
| `yvp-75-htb` | `2CH 13-14` | `2CH.13:has_bridges(1-2,15-16,17-19)` |
| `yvp-75-htb` | `2KI 11-12` | `2KI.11:has_bridges(2-3,13-14)` |
| `yvp-75-htb` | `2SA 18-19` | `2SA.18:ok(1..33); 2SA.19:has_bridges(8-10,11-12,24-25,31-32)` |
| `yvp-75-htb` | `DAN 3-4` | `DAN.3:ok(1..30); DAN.4:has_bridges(10-11)` |
| `yvp-75-htb` | `DEU 12-13` | `DEU.12:has_bridges(4-5,20-23,24-25,26-27)` |
| `yvp-75-htb` | `DEU 22-23` | `DEU.22:has_bridges(13-14,17-19,23-24,25-27)` |
| `yvp-75-htb` | `DEU 28-29` | `DEU.28:has_bridges(2-6,15-19,27-28,47-48)` |
| `yvp-75-htb` | `EXO 7-8` | `EXO.7:has_bridges(22-23)` |
| `yvp-75-htb` | `EZK 20-21` | `EZK.20:has_bridges(5-6,9-10,23-24,27-28)` |
| `yvp-75-htb` | `GEN 31-32` | `GEN.31:has_bridges(1-2,27-28,36-37,47-48)` |
| `yvp-75-htb` | `JON 1-2` | `JON.1:has_bridges(9-10)` |
| `yvp-75-htb` | `LEV 5-6` | `LEV.5:has_bridges(5-6,17-18)` |
| `yvp-75-htb` | `NEH 9-10` | `NEH.9:ok(1..38); NEH.10:has_bridges(2-8,9-13,14-27)` |
| `yvp-75-htb` | `NUM 29-30` | `NUM.29:has_bridges(3-4,9-10,26-27)` |
