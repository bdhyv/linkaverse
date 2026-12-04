//! Linkaverse v1 passage link URI and JSON envelope codec (`spec/link-format.md`).

use crate::json::{self, Value};
use crate::reference::Span;
use crate::{Error, Result};
use std::collections::HashSet;

#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct PassageLink {
    pub version: u32,
    pub source: String,
    pub source_ref: String,
    pub target: Option<String>,
}

impl PassageLink {
    /// Construct and validate a v1 [`PassageLink`].
    pub fn new(
        source: impl Into<String>,
        source_ref: impl Into<String>,
        target: Option<String>,
    ) -> Result<Self> {
        validate(1, source.into(), source_ref.into(), target)
    }

    /// Encode this passage link as a canonical `linkaverse:v1/...` URI.
    pub fn to_uri(&self) -> Result<String> {
        format_link_uri(self)
    }

    /// Encode this passage link as a canonical v1 JSON envelope.
    pub fn to_json(&self) -> Result<String> {
        format_link_json(self)
    }
}

fn is_valid_id(id: &str) -> bool {
    let mut bytes = id.bytes();
    let Some(first) = bytes.next() else {
        return false;
    };
    if !(first.is_ascii_lowercase() || first.is_ascii_digit()) {
        return false;
    }
    bytes.all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'_' || b == b'-')
}

fn validate(
    version: u32,
    source: String,
    source_ref: String,
    target: Option<String>,
) -> Result<PassageLink> {
    if version != 1 {
        return Err(Error::new(format!("unsupported link version: {version}")));
    }
    if !is_valid_id(&source) {
        return Err(Error::new(format!("invalid source ID: {source:?}")));
    }
    let normalized = Span::parse(&source_ref)?.to_string();
    if normalized != source_ref {
        return Err(Error::new(format!(
            "sourceRef must be normalized (expected {normalized:?}, got {source_ref:?})"
        )));
    }
    if let Some(ref t) = target {
        if !is_valid_id(t) {
            return Err(Error::new(format!("invalid target ID: {t:?}")));
        }
    }
    Ok(PassageLink {
        version: 1,
        source,
        source_ref,
        target,
    })
}

fn encode_rfc3986(value: &str) -> String {
    const HEX: &[u8; 16] = b"0123456789ABCDEF";
    let mut out = String::with_capacity(value.len());
    for byte in value.bytes() {
        let unreserved = byte.is_ascii_alphanumeric()
            || matches!(byte, b'-' | b'.' | b'_' | b'~');
        if unreserved {
            out.push(byte as char);
        } else {
            out.push('%');
            out.push(HEX[(byte >> 4) as usize] as char);
            out.push(HEX[(byte & 0x0f) as usize] as char);
        }
    }
    out
}

fn hex_value(b: u8) -> Option<u8> {
    match b {
        b'0'..=b'9' => Some(b - b'0'),
        b'a'..=b'f' => Some(b - b'a' + 10),
        b'A'..=b'F' => Some(b - b'A' + 10),
        _ => None,
    }
}

fn decode_component(raw: &str, label: &str) -> Result<String> {
    let bytes = raw.as_bytes();
    let mut out = Vec::with_capacity(bytes.len());
    let mut i = 0;
    while i < bytes.len() {
        if bytes[i] == b'%' {
            if i + 2 >= bytes.len() {
                return Err(Error::new(format!("malformed percent-escape in {label}")));
            }
            let hi = hex_value(bytes[i + 1])
                .ok_or_else(|| Error::new(format!("malformed percent-escape in {label}")))?;
            let lo = hex_value(bytes[i + 2])
                .ok_or_else(|| Error::new(format!("malformed percent-escape in {label}")))?;
            out.push((hi << 4) | lo);
            i += 3;
        } else {
            out.push(bytes[i]);
            i += 1;
        }
    }
    String::from_utf8(out)
        .map_err(|_| Error::new(format!("invalid UTF-8 percent-encoding in {label}")))
}

fn json_escape(value: &str) -> String {
    let mut out = String::with_capacity(value.len() + 2);
    out.push('"');
    for ch in value.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\x08' => out.push_str("\\b"),
            '\x0c' => out.push_str("\\f"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => {
                out.push_str(&format!("\\u{:04x}", c as u32));
            }
            c => out.push(c),
        }
    }
    out.push('"');
    out
}

/// Format a [`PassageLink`] as a canonical `linkaverse:v1/<source>/<sourceRef>[?target=<target>]` URI.
pub fn format_link_uri(link: &PassageLink) -> Result<String> {
    let validated = validate(
        link.version,
        link.source.clone(),
        link.source_ref.clone(),
        link.target.clone(),
    )?;
    let mut uri = format!(
        "linkaverse:v1/{}/{}",
        encode_rfc3986(&validated.source),
        encode_rfc3986(&validated.source_ref)
    );
    if let Some(ref target) = validated.target {
        uri.push_str("?target=");
        uri.push_str(&encode_rfc3986(target));
    }
    Ok(uri)
}

/// Parse and strictly validate a `linkaverse:v1/...` URI.
pub fn parse_link_uri(uri: &str) -> Result<PassageLink> {
    if uri.is_empty() {
        return Err(Error::new("URI must be a non-empty string"));
    }
    if uri.contains('#') {
        return Err(Error::new(
            "fragment identifiers are not allowed in linkaverse v1 URIs",
        ));
    }
    let Some((scheme, rest)) = uri.split_once(':') else {
        return Err(Error::new("missing URI scheme"));
    };
    if scheme.is_empty() {
        return Err(Error::new("missing URI scheme"));
    }
    if !scheme.eq_ignore_ascii_case("linkaverse") {
        return Err(Error::new(format!("unsupported URI scheme: {scheme:?}")));
    }
    if rest.starts_with("//") {
        return Err(Error::new(
            "authority component is not allowed in linkaverse v1 URIs",
        ));
    }

    let (path_part, query_part) = match rest.split_once('?') {
        Some((p, q)) => (p, Some(q)),
        None => (rest, None),
    };

    let segments: Vec<&str> = path_part.split('/').collect();
    if segments.len() != 3 {
        return Err(Error::new("expected linkaverse:v1/<source>/<sourceRef>"));
    }
    if segments[0] != "v1" {
        return Err(Error::new(format!(
            "unsupported link version segment: {:?}",
            segments[0]
        )));
    }

    let source = decode_component(segments[1], "source")?;
    let source_ref = decode_component(segments[2], "sourceRef")?;

    let mut target = None;
    if let Some(query) = query_part {
        if query.is_empty() {
            return Err(Error::new("empty query string is not allowed"));
        }
        let mut seen = HashSet::new();
        for pair in query.split('&') {
            let Some((raw_key, raw_val)) = pair.split_once('=') else {
                return Err(Error::new(format!("malformed query parameter: {pair:?}")));
            };
            let key = decode_component(raw_key, "query key")?;
            if key != "target" {
                return Err(Error::new(format!("unknown query parameter: {key:?}")));
            }
            if !seen.insert(key) {
                return Err(Error::new("repeated query parameter: 'target'"));
            }
            let val = decode_component(raw_val, "target")?;
            if val.is_empty() {
                return Err(Error::new("target query parameter must not be empty"));
            }
            target = Some(val);
        }
    }

    validate(1, source, source_ref, target)
}

/// Format a [`PassageLink`] as a canonical v1 JSON envelope.
pub fn format_link_json(link: &PassageLink) -> Result<String> {
    let validated = validate(
        link.version,
        link.source.clone(),
        link.source_ref.clone(),
        link.target.clone(),
    )?;
    let mut out = format!(
        "{{\"version\":1,\"source\":{},\"sourceRef\":{}",
        json_escape(&validated.source),
        json_escape(&validated.source_ref)
    );
    if let Some(ref target) = validated.target {
        out.push_str(",\"target\":");
        out.push_str(&json_escape(target));
    }
    out.push('}');
    Ok(out)
}

/// Parse and strictly validate a Linkaverse v1 passage link JSON envelope.
pub fn parse_link_json(input: &str) -> Result<PassageLink> {
    let root = json::parse(input)?;
    let obj = root.object()?;
    for key in obj.keys() {
        if !matches!(key.as_str(), "version" | "source" | "sourceRef" | "target") {
            return Err(Error::new(format!("unknown link field: {key:?}")));
        }
    }
    match obj.get("version") {
        Some(Value::Number(raw)) if raw == "1" => {}
        other => {
            return Err(Error::new(format!("unsupported version: {other:?}")));
        }
    }
    let source = obj
        .get("source")
        .ok_or_else(|| Error::new("missing field 'source'"))?
        .text()?
        .to_owned();
    let source_ref = obj
        .get("sourceRef")
        .ok_or_else(|| Error::new("missing field 'sourceRef'"))?
        .text()?
        .to_owned();
    let target = match obj.get("target") {
        None => None,
        Some(Value::String(s)) if !s.is_empty() => Some(s.clone()),
        Some(_) => {
            return Err(Error::new(
                "target must be omitted rather than null or empty",
            ));
        }
    };
    validate(1, source, source_ref, target)
}
