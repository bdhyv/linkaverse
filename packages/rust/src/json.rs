//! Small JSON reader shared by the runtime bundle loader and the conformance runner.
use crate::{Error, Result};
use std::collections::BTreeMap;

#[derive(Debug)]
pub(crate) enum Value {
    Null,
    Bool(bool),
    Number(String),
    String(String),
    Array(Vec<Value>),
    Object(BTreeMap<String, Value>),
}

impl Value {
    pub(crate) fn object(&self) -> Result<&BTreeMap<String, Value>> {
        match self {
            Self::Object(v) => Ok(v),
            _ => Err(Error::new("expected JSON object")),
        }
    }
    pub(crate) fn array(&self) -> Result<&[Value]> {
        match self {
            Self::Array(v) => Ok(v),
            _ => Err(Error::new("expected JSON array")),
        }
    }
    pub(crate) fn text(&self) -> Result<&str> {
        match self {
            Self::String(v) => Ok(v),
            _ => Err(Error::new("expected JSON string")),
        }
    }
    pub(crate) fn boolean(&self) -> Result<bool> {
        match self {
            Self::Bool(v) => Ok(*v),
            _ => Err(Error::new("expected JSON boolean")),
        }
    }
    pub(crate) fn count(&self) -> Result<u16> {
        match self {
            Self::Number(v) => v.parse().map_err(|_| Error::new("invalid verse count")),
            _ => Err(Error::new("expected verse count")),
        }
    }
    pub(crate) fn int(&self) -> Result<i32> {
        match self {
            Self::Number(v) => v.parse().map_err(|_| Error::new("invalid integer")),
            _ => Err(Error::new("expected integer")),
        }
    }
    pub(crate) fn index(&self) -> Result<usize> {
        match self {
            Self::Number(v) => v.parse().map_err(|_| Error::new("invalid table index")),
            _ => Err(Error::new("expected table index")),
        }
    }
    pub(crate) fn get(&self, key: &str) -> Result<&Value> {
        self.object()?
            .get(key)
            .ok_or_else(|| Error::new(format!("missing field {key}")))
    }
    pub(crate) fn opt(&self, key: &str) -> Result<Option<&Value>> {
        Ok(self.object()?.get(key).filter(|v| !matches!(v, Self::Null)))
    }
    pub(crate) fn list(&self, key: &str) -> Result<&[Value]> {
        Ok(self
            .opt(key)?
            .map(Value::array)
            .transpose()?
            .unwrap_or_default())
    }
    pub(crate) fn string(&self, key: &str) -> Result<Option<String>> {
        self.opt(key)?.map(|v| Ok(v.text()?.to_owned())).transpose()
    }
}

struct Reader<'a> {
    rest: &'a str,
}

pub(crate) fn parse(input: &str) -> Result<Value> {
    let mut r = Reader { rest: input };
    let value = r.value(0)?;
    r.space();
    if !r.rest.is_empty() {
        return Err(Error::new("trailing JSON input"));
    }
    Ok(value)
}

impl Reader<'_> {
    fn space(&mut self) {
        self.rest = self.rest.trim_start_matches([' ', '\n', '\r', '\t']);
    }
    fn take(&mut self, prefix: &str) -> bool {
        if let Some(tail) = self.rest.strip_prefix(prefix) {
            self.rest = tail;
            true
        } else {
            false
        }
    }
    fn expect(&mut self, prefix: &str) -> Result<()> {
        if self.take(prefix) {
            Ok(())
        } else {
            Err(Error::new(format!("expected {prefix:?}")))
        }
    }
    fn value(&mut self, depth: usize) -> Result<Value> {
        if depth > 128 {
            return Err(Error::new("JSON nesting too deep"));
        }
        self.space();
        if self.take("null") {
            return Ok(Value::Null);
        }
        if self.take("true") {
            return Ok(Value::Bool(true));
        }
        if self.take("false") {
            return Ok(Value::Bool(false));
        }
        if self.rest.starts_with('"') {
            return self.string_value().map(Value::String);
        }
        if self.take("[") {
            let mut list = Vec::new();
            self.space();
            if !self.take("]") {
                loop {
                    list.push(self.value(depth + 1)?);
                    self.space();
                    if self.take("]") {
                        break;
                    }
                    self.expect(",")?;
                }
            }
            return Ok(Value::Array(list));
        }
        if self.take("{") {
            let mut map = BTreeMap::new();
            self.space();
            if !self.take("}") {
                loop {
                    self.space();
                    let key = self.string_value()?;
                    self.space();
                    self.expect(":")?;
                    if map.insert(key, self.value(depth + 1)?).is_some() {
                        return Err(Error::new("duplicate JSON key"));
                    }
                    self.space();
                    if self.take("}") {
                        break;
                    }
                    self.expect(",")?;
                }
            }
            return Ok(Value::Object(map));
        }
        self.number()
    }
    fn digits(&mut self) -> Result<()> {
        let n = self.rest.bytes().take_while(u8::is_ascii_digit).count();
        if n == 0 {
            return Err(Error::new("expected digit"));
        }
        self.rest = &self.rest[n..];
        Ok(())
    }
    fn number(&mut self) -> Result<Value> {
        let start = self.rest;
        self.take("-");
        if !self.take("0") {
            self.digits()?;
        }
        if self.take(".") {
            self.digits()?;
        }
        if self.take("e") || self.take("E") {
            if !self.take("-") {
                self.take("+");
            }
            self.digits()?;
        }
        Ok(Value::Number(
            start[..start.len() - self.rest.len()].to_owned(),
        ))
    }
    fn hex(&mut self) -> Result<u16> {
        let hex = self
            .rest
            .get(..4)
            .filter(|s| s.bytes().all(|b| b.is_ascii_hexdigit()))
            .ok_or_else(|| Error::new("invalid Unicode escape"))?;
        self.rest = &self.rest[4..];
        u16::from_str_radix(hex, 16).map_err(|_| Error::new("invalid Unicode escape"))
    }
    fn string_value(&mut self) -> Result<String> {
        self.expect("\"")?;
        let mut out = String::new();
        loop {
            let n = self
                .rest
                .bytes()
                .take_while(|&b| b >= 32 && b != b'"' && b != b'\\')
                .count();
            out.push_str(&self.rest[..n]);
            self.rest = &self.rest[n..];
            if self.take("\"") {
                return Ok(out);
            }
            self.expect("\\")?;
            let (&esc, _) = self
                .rest
                .as_bytes()
                .split_first()
                .ok_or_else(|| Error::new("missing escape"))?;
            if !esc.is_ascii() {
                return Err(Error::new("invalid escape"));
            }
            self.rest = &self.rest[1..];
            out.push(match esc {
                b'"' => '"',
                b'\\' => '\\',
                b'/' => '/',
                b'b' => '\x08',
                b'f' => '\x0c',
                b'n' => '\n',
                b'r' => '\r',
                b't' => '\t',
                b'u' => {
                    let a = self.hex()?;
                    let cp = if (0xd800..=0xdbff).contains(&a) {
                        self.expect("\\u")?;
                        let b = self.hex()?;
                        if !(0xdc00..=0xdfff).contains(&b) {
                            return Err(Error::new("invalid low surrogate"));
                        }
                        0x10000 + ((u32::from(a) - 0xd800) << 10) + (u32::from(b) - 0xdc00)
                    } else {
                        u32::from(a)
                    };
                    char::from_u32(cp).ok_or_else(|| Error::new("invalid Unicode scalar"))?
                }
                _ => return Err(Error::new("unknown JSON escape")),
            });
        }
    }
}
