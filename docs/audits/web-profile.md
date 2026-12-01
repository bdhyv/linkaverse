# World English Bible Classic

The `web` profile describes the publisher’s American English Classic edition including the Apocrypha, identified as `eng-web`. On 2026-12-01 the USFM archive had SHA-256 `9d0fc1372e34140da9fad77175fd3da69adee997f5f6c21b5db3e74811625966`. Running the repository structural extractor on its 83 files yielded 81 numbered books and 1,402 chapters. Two files contain peripheral material. [Publisher edition](https://ebible.org/eng-web/) · [USFM archive](https://www.ebible.org/Scriptures/eng-web_usfm.zip)

Six USFM markers explicitly span multiple verses, including Sirach 26:19–27 and 4 Maccabees 8:28–29. Three internal numbers are skipped in Greek Esther (4:6, 9:5 and 9:30). The profile records those as editorial numbering gaps. For a single such gap, the resolver returns `unmapped` and offers the surrounding verses. Their manuscript cause and footnote placement have not been established.

A separate check of YouVersion Bible 206 found 80 indexed books. Its index includes seven verses under the Psalm 151 chapter token `PS2.1_1`, omits the publisher’s separate `DAG` book and ends 4 Maccabees 8 at marker 28. In the overlapping books, all other chapter maxima agreed. The publisher USFM supplies the Classic profile’s canon, bridges and fingerprint. The registry keeps Platform 206 as a separate profile. [Platform edition](https://www.bible.com/versions/206)
