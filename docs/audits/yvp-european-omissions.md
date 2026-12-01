# European edition omission checks

Checked 2026-12-01. Each column reports the 16 diagnostic New Testament coordinates in `CRITICAL_TEXT_VERSES`. For each edition, the Platform index and the HTML verse-marker attributes agreed on every coordinate. Both adjacent verse numbers were present for each gap. [Probe implementation](../../tools/yvp/extract_profile.py) · [Platform API](https://developers.youversion.com/)

| Coordinate | Ostervald (131) | Kulish–Puliui (188) | Swedish Core Bible (1111) |
| --- | --- | --- | --- |
| `ACT 8:37` | Present | Present | Present |
| `ACT 15:34` | Present | Present | Present |
| `ACT 24:7` | Present | Present | Present |
| `ACT 28:29` | Present | Present | Present |
| `JHN 5:4` | Present | Present | Gap |
| `LUK 17:36` | Present | Present | Present |
| `LUK 23:17` | Present | Present | Gap |
| `MAT 17:21` | Present | Present | Present |
| `MAT 18:11` | Present | Present | Gap |
| `MAT 23:14` | Present | Present | Gap |
| `MRK 7:16` | Present | Present | Gap |
| `MRK 9:44` | Present | Present | Gap |
| `MRK 9:46` | Present | Present | Gap |
| `MRK 11:26` | Present | Present | Gap |
| `MRK 15:28` | Present | Present | Gap |
| `ROM 16:24` | Present | Present | Present |

The Swedish Core Bible profile records the nine gaps with their surrounding references as fallbacks. Ostervald and Kulish–Puliui have numbered markers at all 16 coordinates. These probes measure numbered markers in the main text. They do not establish whether an editorial note discusses the missing coordinate. No sampled chapter contained a numbered verse bridge. [Ostervald](https://api.youversion.com/v1/bibles/131/index) · [Kulish–Puliui](https://api.youversion.com/v1/bibles/188/index) · [Swedish Core Bible](https://api.youversion.com/v1/bibles/1111/index)

To reproduce the check, use the edition’s index and the HTML from `/v1/bibles/{id}/passages/{book}.{chapter}?format=html`. Compare the index verse IDs with `yv-v` marker values, including any ranges covering the candidate. Check the adjacent verse numbers and bracketed `yv-vlbl` labels. Each edition supplied 15 diagnostic chapters.
