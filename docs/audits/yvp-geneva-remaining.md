# Geneva: remaining divergent chapters (2026-12-24)

Two independent rubric v2 readings agreed on all 773 printed markers across
the remaining 32 chapters of `yvp-2163-enggnv` (`tier_1_llm_verified`).
The [earlier audit](yvp-geneva-webus-triage.md) covers the other eight.
There are 559 exact markers, 195 renumberings, 15 one-to-two splits and
four markers forming two merged pairs. The resolver was checked against the
accepted point sets in both directions (773 Geneva and 786 English points).
English `SNG 1:1` has no separate numbered counterpart: abstain in the reverse
direction instead of aliasing Geneva `SNG 1:1`, which already maps to `SNG 1:2`.

## Witnesses and checks

- The live Platform `/v1/bibles/2163/index`, the reconstructed registry and
  [Geneva JSON](https://github.com/thiagobodruk/bible/blob/4df01c77a3d91e261db756e9230a77ad0f0bb582/json/en_gnv.json)
  agree on all 1,189 chapter maxima (fingerprint
  `sha256:3b49b1e308f3e40c062ffbba7d30d74790fea385b027efa8bc8079d11fa92709`).
  This checks structure, not the wording of the Platform edition. Cross-check
  against [CC0 enggnv](https://github.com/kahunapule/enggnv/tree/7ff90b193427b5c1e008aa2a02b2bf25f3b9b1ec):
  split by printed markers, remove paragraph markers, lowercase and retain
  ASCII letters. All 1,188 chapters outside `GEN 38` agree marker by marker;
  that excluded chapter has irregular markers and is not in this review.
- Open [ASV 1901](https://github.com/thiagobodruk/bible/blob/4df01c77a3d91e261db756e9230a77ad0f0bb582/json/en_asv.json)
  was used only where the full chapter and each neighboring chapter used
  for context matched the registered marker sequence and English bounds.
  Do not assume positional JSON preserves omitted numbers elsewhere.
- The first passes on `ROM 1` (ASV, uncertain internal boundaries) and
  `3JN 1` (LSV export, non-substantive final marker) failed review and
  contributed no accepted rows. Two fresh blind readings compared each
  complete chapter to the [Free Bible Version](https://github.com/thiagobodruk/bible/blob/4df01c77a3d91e261db756e9230a77ad0f0bb582/json/en_fbv.json)
  (Free Bible Ministry, CC BY-SA; registered as `yvp-1932-fbv`). Both
  replacement windows have full English numbering and substantive blocks.
- Use `chapter_pilot.prepare` with the pre-change registry at `6e76c12`,
  target ID 2163 and ASV ID 12 or FBV ID 1932. Use unmodified JSON string
  values, one-based positions, only the target chapter, and the complete
  anchor chapter plus up to five markers each side from adjacent chapters
  for ASV. Bind the chapter signature, not an automatic plan ID. Require
  full source coverage, identical relations and targets, and both checks
  verified per row via `chapter_pilot.compare`. The review ledger instead
  binds the resulting **post-change** signatures.

## Accepted packet receipts

Each entry gives source count, anchor, minimum confidence across both readings,
exceptions to pointwise identity, and packet SHA-256. Confidence alone does
not establish consensus. Only structural results are retained.

- `1SA 20` (43, ASV, 98): `1SA 20:42-43` → `1SA 20:42`. `25ea54e1a33426ce7fede564ea4e0e9468d40a0024d061ae14ed9238ac96571d`
- `1SA 23` (28, ASV, 99): identity. `c58e4c2cbeb1f2088db572b6e2309914a7a575e4888081d8734f92d908177528`
- `1SA 24` (23, ASV, 99): `1SA 24:1` → `1SA 23:29`; `1SA 24:2-23` → `1SA 24:1-22`. `b8deff3f18ffcda6feac6b52dd4fa844f5eb86ee01faaed756fce6a8cc2308e8`
- `2CO 13` (13, ASV, 99): `2CO 13:12` → `2CO 13:12-13`; `2CO 13:13` → `2CO 13:14`. `7f1b2416762acc20f8471965ac477bf9315e2d088e7ac651ab76a5efc15e97a0`
- `2JN 1` (12, ASV, 99): `2JN 1:11` → `2JN 1:11-12`; `2JN 1:12` → `2JN 1:13`. `4142a65f1fbbadaeef5279aabce0919a29e4a4bc22f3e606df42794cb8c7cc43`
- `2SA 1` (26, ASV, 98): `2SA 1:26` → `2SA 1:26-27`. `0d878e6034331d12d4cce0fcec0c0a9b75474057164e9268c6c8a44e26d20c94`
- `3JN 1` (14, FBV, 99): `3JN 1:14` → `3JN 1:14-15`. `45e97efa540a48fcb973ba941f6905f30998cccfabcfd02846730d6493e558cd`
- `DAN 3` (33, ASV, 99): `DAN 3:31-33` → `DAN 4:1-3`. `1b47c341190694a6c17bdd005c07a3a3595af319e485999e6770906b6a57d923`
- `DAN 4` (34, ASV, 98): `DAN 4:1-34` → `DAN 4:4-37`. `8a0397cf8818f0b24f434f25ce8618afe3721e16e5bbf9730e4cd007cf3dd4c2`
- `ECC 4` (17, ASV, 98): `ECC 4:17` → `ECC 5:1`. `b354a30d4f26dcb760ffa9e7685704e30997efc458784cf529273a527b298b04`
- `ECC 5` (19, ASV, 99): `ECC 5:1-19` → `ECC 5:2-20`. `d18257650db37fa448a7788bbda9fbdc967aef96e052e9aa70aec574861f3b25`
- `ECC 6` (10, ASV, 99): identity. `e7e75c31e495e94667acd6615b0cf2ba139066abc1a4822e9acb0c6ca14ab3ab`
- `ECC 7` (31, ASV, 98): `ECC 7:1-2` → `ECC 6:11-12`; `ECC 7:3-31` → `ECC 7:1-29`. `c80743ec39cc174b79ed6c088fa9559acbb39d07be6f586b6e92c63de9ee8e8f`
- `EST 2` (22, ASV, 99): `EST 2:22` → `EST 2:22-23`. `83ace20187b9cfd87d4abfd66d3f80e195d2b70035c972fbc5ea0b98190f529e`
- `EZK 1` (29, ASV, 99): `EZK 1:28-29` → `EZK 1:28`. `39ed48ca44ccbca0e54ec63d17d2b0d9db91212e0a6f891873a2ce81d8089125`
- `EZK 20` (48, ASV, 99): `EZK 20:48` → `EZK 20:48-49`. `f20537c38c3eea9b878160f8b2ea9f20527cb21c872f8a2772d05cc386426aff`
- `GAL 1` (23, ASV, 99): `GAL 1:21` → `GAL 1:21-22`; `GAL 1:22-23` → `GAL 1:23-24`. `2144486395c6655806676126933bd9a0f720294be86e70427b8fb57978b26626`
- `HOS 13` (15, ASV, 97): identity. `3383be214d9b8f86704b521652e0bfe3e11ccd60c2e7eb79082812d313730fd8`
- `HOS 14` (10, ASV, 99): `HOS 14:1` → `HOS 13:16`; `HOS 14:2-10` → `HOS 14:1-9`. `280281402aa620b1834151bf4dd3c670ff44ee6ea07ff466171b305afbde70c3`
- `ISA 52` (14, ASV, 99): `ISA 52:14` → `ISA 52:14-15`. `66d7fc23ae6c66ee4108913f30af8fc3d0a1235146f98b3027cbe776a55530db`
- `JER 49` (38, ASV, 99): `JER 49:38` → `JER 49:38-39`. `25391144dd679b0af5e8a17d387759782cfc54743e4d1025f75644030e63be43`
- `JOB 6` (29, ASV, 98): `JOB 6:29` → `JOB 6:29-30`. `8e005534c1649b6db41805bf720c018cefda3e9092fa328a91c76d78b2c7ebd3`
- `LUK 15` (31, ASV, 99): `LUK 15:31` → `LUK 15:31-32`. `e8cee3fbe329afb7efa1536ff4dde47564e3d5f315e73451b9e8e7dc387d03cb`
- `NUM 12` (15, ASV, 99): identity. `1824ce8d680902e42d24eaaa244ae0f12624be65fd2f2857c1644f6bd1099b47`
- `NUM 13` (34, ASV, 99): `NUM 13:1` → `NUM 12:16`; `NUM 13:2-34` → `NUM 13:1-33`. `aa0e431101ed5fe52c19290940d415944bb3449484df443c67a063f94a11626d`
- `NUM 29` (39, ASV, 99): identity. `1967c0cd1f7a41b13fdd6dc06006f54841ef7c6759afe852ff4211adef9c3514`
- `NUM 30` (17, ASV, 99): `NUM 30:1` → `NUM 29:40`; `NUM 30:2-17` → `NUM 30:1-16`. `f50a03f2b2d0c63bea61b50a4d32f873b49064cac0fd426739c34d9ce8e113a1`
- `PRO 8` (35, ASV, 99): `PRO 8:33` → `PRO 8:33-34`; `PRO 8:34-35` → `PRO 8:35-36`. `e3c15062c86fb3ebccc18bc1a70daebbeb507b60f31b8ada4b476fd6612ddbb7`
- `PSA 13` (5, ASV, 99): `PSA 13:5` → `PSA 13:5-6`. `8938a2cc6f24c2217b61d2145c2b2a521b9846630823dc24826d7e9434ef5610`
- `PSA 72` (19, ASV, 99): `PSA 72:19` → `PSA 72:19-20`. `a6fbbfde46e6bcaf220ede369fb2d2346f0d8ab9aab93d5789939a4b44367548`
- `ROM 1` (31, FBV, 96): `ROM 1:30` → `ROM 1:30-31`; `ROM 1:31` → `ROM 1:32`. `57c2321083db99dcebe5345a4dbe32d2b25b385185de47f8731f9cb61f3e5ad8`
- `SNG 1` (16, ASV, 99): `SNG 1:1-16` → `SNG 1:2-17`. `739ca92d410e28e686f18fca2ec65e11bfae43a4db2380f13c010be0fe404283`
