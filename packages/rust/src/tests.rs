use super::*;
use crate::json::Value;
use std::process::Command;
use std::{env, fs, path::Path};

const ROOT: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../..");

fn run_conformance(engine: &Engine, compare: Option<&Engine>) -> Result<usize> {
    let root = Path::new(ROOT);
    let mut files: Vec<_> = fs::read_dir(root.join("conformance/v1"))
        .unwrap()
        .map(|e| e.unwrap().path())
        .filter(|p| p.extension().is_some_and(|e| e == "json"))
        .collect();
    files.sort();
    let mut count = 0;
    for path in files {
        let suite = json::parse(&fs::read_to_string(&path).unwrap())?;
        for case in suite.get("cases")?.array()? {
            let id = case.get("id")?.text()?;
            let src_ref = case.get("sourceRef")?.text()?;
            let src = case.get("source")?.text()?;
            let dst = case.get("target")?.text()?;
            let r = engine
                .resolve(src_ref, src, dst)
                .unwrap_or_else(|e| panic!("{id}: {e}"));
            let exp = case.get("expected")?;
            assert_eq!(r.status.as_str(), exp.get("status")?.text()?, "{id}");
            let targets = exp
                .get("targets")?
                .array()?
                .iter()
                .map(Value::text)
                .collect::<Result<Vec<_>>>()?;
            assert_eq!(r.targets, targets, "{id}");
            if let Some(ref_value) = exp.object()?.get("fallbackRef") {
                let expected = match ref_value {
                    Value::Null => None,
                    v => Some(v.text()?),
                };
                assert_eq!(
                    r.fallback.as_ref().map(|f| f.reference.as_str()),
                    expected,
                    "{id}"
                );
            }
            if let Some(fb) = exp.opt("fallback")? {
                let actual = r
                    .fallback
                    .as_ref()
                    .unwrap_or_else(|| panic!("{id}: missing fallback"));
                assert_eq!(actual.reference, fb.get("ref")?.text()?, "{id}");
                if let Some(value) = fb.opt("inFootnote")? {
                    assert_eq!(actual.in_footnote, value.boolean()?, "{id}");
                }
            }
            if let Some(other) = compare {
                let ref_res = other.resolve(src_ref, src, dst)?;
                assert_eq!(r.status, ref_res.status, "v2 parity status {id}");
                assert_eq!(r.targets, ref_res.targets, "v2 parity targets {id}");
                assert_eq!(r.fallback, ref_res.fallback, "v2 parity fallback {id}");
                assert_eq!(r.hops, ref_res.hops, "v2 parity hops {id}");
            }
            count += 1;
        }
    }
    assert!(count > 0, "no conformance cases discovered");
    Ok(count)
}

#[test]
fn entire_v1_conformance_suite() -> Result<()> {
    let root = Path::new(ROOT);
    let data = fs::read_to_string(root.join("web/bundle.json")).unwrap();
    let engine = Engine::from_bundle(&data)?;
    let count = run_conformance(&engine, None)?;
    println!(
        "Passed {count} v1 conformance cases for {} catalog IDs",
        engine.available_ids().len()
    );
    Ok(())
}

fn check_catalog(engines: &[&Engine]) -> Result<()> {
    let output = Command::new("python3")
        .arg(Path::new(ROOT).join("tools/sdk_probes.py"))
        .output()
        .expect("invoke tools/sdk_probes.py");
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let corpus = json::parse(std::str::from_utf8(&output.stdout).unwrap())?;
    let aliases = corpus.get("aliases")?.object()?;
    for (id, profile) in aliases {
        for engine in engines {
            assert_eq!(
                engine.profile_id_for_youversion(id.parse().unwrap()),
                Some(profile.text()?)
            );
        }
    }
    let cases = corpus.get("cases")?.array()?;
    assert!(!cases.is_empty());
    for case in cases {
        let source = case.get("source")?.text()?;
        let target = case.get("target")?.text()?;
        let reference = case.get("sourceRef")?.text()?;
        let id = format!("{source} {reference} -> {target}");
        let targets = case
            .get("targets")?
            .array()?
            .iter()
            .map(Value::text)
            .collect::<Result<Vec<_>>>()?;
        let mut hops = Vec::new();
        for hop in case.get("hops")?.array()? {
            hops.push(Hop {
                from: hop.get("from")?.text()?.to_owned(),
                to: hop.get("to")?.text()?.to_owned(),
                reference: hop.get("ref")?.text()?.to_owned(),
            });
        }
        let fallback = match case.opt("fallback")? {
            Some(fb) => Some((
                fb.get("ref")?.text()?,
                fb.get("kind")?.text()?,
                fb.get("inFootnote")?.boolean()?,
            )),
            None => None,
        };
        for engine in engines {
            let r = engine.resolve(reference, source, target)?;
            assert_eq!(r.source, source, "{id}");
            assert_eq!(r.target, target, "{id}");
            assert_eq!(r.source_ref, reference, "{id}");
            assert_eq!(r.status.as_str(), case.get("status")?.text()?, "{id}");
            assert_eq!(r.targets, targets, "{id}");
            assert_eq!(r.hops, hops, "{id}");
            let actual = r
                .fallback
                .as_ref()
                .map(|f| (f.reference.as_str(), f.kind, f.in_footnote));
            assert_eq!(actual, fallback, "{id}");
        }
    }
    println!(
        "Rust catalog parity: {} probes, {} numeric IDs",
        cases.len(),
        aliases.len()
    );
    Ok(())
}

#[test]
fn entire_v2_compact_conformance_suite() -> Result<()> {
    let root = Path::new(ROOT);
    let tmp = env::temp_dir().join(format!("linkaverse-rust-compact-{}.json", std::process::id()));
    let status = Command::new("python3")
        .arg(root.join("tools/build_bundle.py"))
        .arg("--compact")
        .arg("--out")
        .arg(&tmp)
        .status()
        .expect("invoke tools/build_bundle.py --compact");
    assert!(status.success(), "tools/build_bundle.py --compact failed");
    let compact_data = fs::read_to_string(&tmp).unwrap();
    let _ = fs::remove_file(&tmp);

    let full_data = fs::read_to_string(root.join("web/bundle.json")).unwrap();
    let full = Engine::from_bundle(&full_data)?;
    let compact = Engine::from_bundle(&compact_data)?;
    assert_eq!(compact.available_ids(), full.available_ids());
    for eng in [&full, &compact] {
        assert_eq!(eng.profile_id_for_youversion(59), Some("yvp-59-esv"));
        assert_eq!(eng.profile_id_for_youversion(116), Some("yvp-116-nlt"));
        assert_eq!(eng.profile_id_for_youversion(111), Some("yvp-111-niv11"));
        assert_eq!(eng.profile_id_for_youversion(93), Some("yvp-93-lsg"));
        assert_eq!(eng.profile_id_for_youversion(3034), Some("yvp-3034-bsb"));
        assert_eq!(eng.profile_id_for_youversion(0), None);
        assert_eq!(eng.profile_id_for_youversion(999_999), None);

        let rev = eng.resolve_youversion("REV 12:17", 59, 116)?;
        assert_eq!(rev.status, Status::Split);
        assert_eq!(rev.targets, ["REV 12:17-18"]);

        let mat = eng.resolve_youversion("MAT 12:47", 116, 59)?;
        assert_eq!(mat.status, Status::AbsentTextualVariant);
        assert!(mat.targets.is_empty());
        let fb = mat.fallback.as_ref().expect("expected MAT 12:47 fallback");
        assert_eq!(fb.reference, "MAT 12:46-48");
        assert!(fb.in_footnote);

        let num = eng.resolve_youversion("NUM 1:20", 59, 116)?;
        assert_eq!(num.status, Status::Merged);
        assert_eq!(num.targets, ["NUM 1:20-21"]);

        assert!(eng.resolve_youversion("JHN 3:16", 999_999, 116).is_err());
        assert!(eng.resolve_youversion("JHN 3:16", 59, 0).is_err());
    }
    let count = run_conformance(&compact, Some(&full))?;
    check_catalog(&[&full, &compact])?;
    println!(
        "Passed {count} v2 compact conformance cases with exact v1 parity ({} bytes)",
        compact_data.len()
    );
    Ok(())
}

#[test]
fn json_handles_unicode_and_rejects_malformed_input() {
    assert_eq!(
        json::parse(r#""\uD83C\uDF0D é \u00e9""#)
            .unwrap()
            .text()
            .unwrap(),
        "🌍 é é"
    );
    for input in [
        r#""\uD83C""#,
        r#""\uDC00""#,
        "01",
        "1e",
        "[1,]",
        "true false",
        "{",
        r#"{"a":1,"a":2}"#,
    ] {
        assert!(json::parse(input).is_err(), "{input}");
    }
}

#[test]
fn validation_and_hop_trace() -> Result<()> {
    let data = r#"{"bundleVersion":"1.0.0","schemes":{"root":{"basedOn":null,"maxVerses":{"GEN":[3]}}},"profiles":{"a":{"base":"root","canon":{"type":"custom","books":["GEN"]}},"b":{"base":"root","canon":{"type":"protestant_66"}}}}"#;
    let e = Engine::from_bundle(data)?;
    let r = e.resolve("GEN 1:1-2", "a", "b")?;
    assert_eq!(r.targets, ["GEN 1:1-2"]);
    assert_eq!(r.hops.len(), 2);
    assert_eq!(
        (&*r.hops[0].from, &*r.hops[0].to, &*r.hops[0].reference),
        ("a", "root", "GEN 1:1-2")
    );
    assert_eq!((&*r.hops[1].from, &*r.hops[1].to), ("root", "b"));
    assert!(e.resolve("GEN 1:3-1", "a", "b").is_err());
    assert!(e.resolve("GEN 1:1", "no-such-profile", "b").is_err());
    assert!(Engine::from_bundle(&data.replace("null", "\"root\"")).is_err());
    Ok(())
}

#[test]
fn compact_v2_rules_and_error_handling() -> Result<()> {
    let compact = r#"{
        "bundleVersion": "2.0.0",
        "tables": {
            "chapters": [[36, 52, 56], [36, 52, 56]],
            "rules": [
                ["EZA", 1, 1, 36, 2, 0, "cross_book", "2ES"],
                ["PSA", 2, 1, 5, -1, 1, "parallel_range"],
                ["GEN 1:1", "GEN 1:1a", "partial"]
            ],
            "canons": [{"type": "custom", "books": ["EZA"]}, {"type": "custom", "books": ["2ES", "PSA", "GEN"]}],
            "overrides": [[1, 36]],
            "mvo": [{"EZA": 0}],
            "bridgeRefs": ["EZA 1:1-2"],
            "br": [[0]],
            "om": [[{"ref": "2ES 3:36", "reason": "textual_variant", "fallbackAnchor": "2ES 3:35", "inFootnote": true}]],
            "mo": [[0]],
            "um": [["GEN 1:2"]]
        },
        "schemes": {
            "org": {"name": "Original", "basedOn": null, "maxVerses": {"2ES": 0, "PSA": 0, "GEN": 0}, "mappings": []},
            "eth": {"name": "Ethiopic", "basedOn": "org", "maxVerses": {"EZA": 1, "GEN": 1, "PSA": 1}, "mappings": [0], "um": ["GEN 2", ["PSA 3", "parent"]]}
        },
        "profiles": {
            "p_eth": {"base": "eth", "abbr": "ETH", "lang": "amh", "canon": 0, "mvo": 0, "br": 0},
            "p_org": {"base": "org", "abbr": "ORG", "lang": "eng", "canon": 1, "om": 0, "um": 0}
        }
    }"#;
    let e = Engine::from_bundle(compact)?;
    let r = e.resolve("EZA 1:1", "p_eth", "p_org")?;
    assert_eq!(r.status, Status::Renumbered);
    assert_eq!(r.targets, ["2ES 3:1"]);
    let br = e.resolve("2ES 3:1", "p_org", "p_eth")?;
    assert_eq!(br.status, Status::Merged);
    assert_eq!(br.targets, ["EZA 1:1-2"]);
    let om = e.resolve("EZA 1:36", "p_eth", "p_org")?;
    assert_eq!(om.status, Status::AbsentTextualVariant);
    assert_eq!(om.fallback.as_ref().unwrap().reference, "2ES 3:35");
    // Profile-level & scheme-level unmapped in compact v2
    assert_eq!(e.resolve("GEN 1:2", "org", "p_org")?.status, Status::Unmapped);
    assert_eq!(e.resolve("GEN 2:1", "eth", "org")?.status, Status::Unmapped);
    assert_eq!(e.resolve("PSA 3:1", "org", "eth")?.status, Status::Unmapped);

    // Unsupported version
    assert!(Engine::from_bundle(&compact.replace("2.0.0", "3.0.0")).is_err());
    // Out-of-bounds table index
    assert!(Engine::from_bundle(&compact.replace("\"canon\": 0", "\"canon\": 99")).is_err());
    // Odd-length override deltas
    assert!(Engine::from_bundle(&compact.replace("[[1, 36]]", "[[1, 36, 2]]")).is_err());

    // Compact v2 explicit ext: null suppresses yvp-<id>- inference, while omitted ext infers it
    let with_yvp = compact.replace(
        "\"p_eth\": {\"base\": \"eth\", \"abbr\": \"ETH\", \"lang\": \"amh\", \"canon\": 0, \"mvo\": 0, \"br\": 0},",
        "\"yvp-777-eth\": {\"base\": \"eth\", \"abbr\": \"ETH\", \"lang\": \"amh\", \"canon\": 0, \"mvo\": 0, \"br\": 0},\n        \"yvp-888-null\": {\"base\": \"eth\", \"abbr\": \"NUL\", \"lang\": \"amh\", \"canon\": 0, \"ext\": null},",
    );
    let e_yvp = Engine::from_bundle(&with_yvp)?;
    assert_eq!(e_yvp.profile_id_for_youversion(777), Some("yvp-777-eth"));
    assert_eq!(e_yvp.profile_id_for_youversion(888), None);
    Ok(())
}

#[test]
fn passage_link_uri_and_json_round_trip() -> Result<()> {
    let uri = "linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011";
    let link = crate::parse_link_uri(uri)?;
    assert_eq!(link.version, 1);
    assert_eq!(link.source, "kjv-1769");
    assert_eq!(link.source_ref, "MAT 18:11");
    assert_eq!(link.target.as_deref(), Some("niv-2011"));
    assert_eq!(link.to_uri()?, uri);
    assert_eq!(
        link.to_json()?,
        r#"{"version":1,"source":"kjv-1769","sourceRef":"MAT 18:11","target":"niv-2011"}"#
    );
    assert_eq!(crate::parse_link_json(&link.to_json()?)?, link);

    // Case-insensitive scheme and omitted target
    let no_target = crate::parse_link_uri("LINKAVERSE:v1/org/PSA%2051%3A0")?;
    assert_eq!(no_target.target, None);
    assert_eq!(no_target.to_uri()?, "linkaverse:v1/org/PSA%2051%3A0");
    assert_eq!(
        no_target.to_json()?,
        r#"{"version":1,"source":"org","sourceRef":"PSA 51:0"}"#
    );
    assert_eq!(crate::parse_link_json(&no_target.to_json()?)?, no_target);

    // Ranges, subverses, and cross-chapter spans
    for reference in ["PSA 51:0", "REV 13:1a", "MAL 4:1-6", "GEN 31:55-32:2"] {
        let constructed = crate::PassageLink::new("eng", reference, None)?;
        assert_eq!(crate::parse_link_uri(&constructed.to_uri()?)?, constructed);
        assert_eq!(crate::parse_link_json(&constructed.to_json()?)?, constructed);
    }

    // Spec example resolves to expected fallback in the real bundle
    let engine = Engine::from_bundle(
        &fs::read_to_string(Path::new(ROOT).join("web/bundle.json")).unwrap(),
    )?;
    let res = engine.resolve(
        &link.source_ref,
        &link.source,
        link.target.as_deref().unwrap_or(&link.source),
    )?;
    assert_eq!(res.status, Status::AbsentTextualVariant);
    assert!(res.targets.is_empty());
    assert_eq!(
        res.fallback.as_ref().map(|f| f.reference.as_str()),
        Some("MAT 18:10-12")
    );
    Ok(())
}

#[test]
fn passage_link_rejects_malformed_uris_and_json() {
    let bad_uris = [
        "",
        "https://linkaverse.org/v1/eng/JHN%203%3A16",
        "linkaverse://v1/eng/JHN%203%3A16",
        "linkaverse:v2/eng/JHN%203%3A16",
        "linkaverse:v1/eng/JHN%203%3A16#frag",
        "linkaverse:v1/eng/JHN%203%3A16?target=",
        "linkaverse:v1/eng/JHN%203%3A16?target=org&target=lxx",
        "linkaverse:v1/eng/JHN%203%3A16?foo=bar",
        "linkaverse:v1/eng/JHN%203%3A16?",
        "linkaverse:v1/ENG/JHN%203%3A16",
        "linkaverse:v1/eng/JHN%2G3%3A16",
        "linkaverse:v1/eng/JHN%FF3%3A16",
        "linkaverse:v1/eng/JHN%203%3A16-16",
        "linkaverse:v1/eng/JHN%2003%3A16",
        "linkaverse:v1/eng",
    ];
    for uri in bad_uris {
        assert!(
            crate::parse_link_uri(uri).is_err(),
            "expected URI to fail: {uri}"
        );
    }

    let bad_json = [
        r#"[]"#,
        r#"{"version":2,"source":"eng","sourceRef":"JHN 3:16"}"#,
        r#"{"version":1.0,"source":"eng","sourceRef":"JHN 3:16"}"#,
        r#"{"version":true,"source":"eng","sourceRef":"JHN 3:16"}"#,
        r#"{"version":"1","source":"eng","sourceRef":"JHN 3:16"}"#,
        r#"{"version":1,"source":"eng","sourceRef":"JHN 3:16","target":null}"#,
        r#"{"version":1,"source":"eng","sourceRef":"JHN 3:16","target":""}"#,
        r#"{"version":1,"source":"eng","sourceRef":"JHN 3:16","extra":1}"#,
        r#"{"version":1,"source":"eng","sourceRef":"JHN 3:16","source":"org"}"#,
        r#"{"version":1,"source":"eng","sourceRef":"JHN 3:16-16"}"#,
    ];
    for raw in bad_json {
        assert!(
            crate::parse_link_json(raw).is_err(),
            "expected JSON to fail: {raw}"
        );
    }

    // Reject invalid PassageLink structs when formatting directly
    let bad_struct = crate::PassageLink {
        version: 2,
        source: "eng".into(),
        source_ref: "JHN 3:16".into(),
        target: None,
    };
    assert!(bad_struct.to_uri().is_err());
    assert!(bad_struct.to_json().is_err());
}
