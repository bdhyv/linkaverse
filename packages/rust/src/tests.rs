use super::*;
use crate::json::Value;
use std::{fs, path::Path};

const ROOT: &str = concat!(env!("CARGO_MANIFEST_DIR"), "/../..");

#[test]
fn entire_v1_conformance_suite() -> Result<()> {
    let root = Path::new(ROOT);
    let data = fs::read_to_string(root.join("web/bundle.json")).unwrap();
    let engine = Engine::from_bundle(&data)?;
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
            let r = engine
                .resolve(
                    case.get("sourceRef")?.text()?,
                    case.get("source")?.text()?,
                    case.get("target")?.text()?,
                )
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
            count += 1;
        }
    }
    assert!(count > 0, "no conformance cases discovered");
    println!(
        "Passed {count} conformance cases for {} catalog IDs",
        engine.available_ids().len()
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
