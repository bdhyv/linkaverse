use crate::json::{self, Value};
use crate::reference::{Maxima, Point, Span};
use crate::{Engine, Error, Result};
use std::collections::{HashMap, HashSet};
use std::sync::Arc;

const OLD: &str = "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL";
const NEW: &str = "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV";

#[derive(Clone)]
pub(crate) struct Omission {
    pub reason: String,
    pub fallback: Option<String>,
    pub footnote: bool,
    pub note: Option<String>,
}

#[derive(Clone)]
pub(crate) struct Mapping {
    pub points: Vec<Point>,
    pub kind: String,
    pub note: Option<String>,
}

#[derive(Clone)]
struct RuleEntry {
    source: String,
    target: String,
    kind: String,
    note: Option<String>,
}

#[derive(Clone)]
struct UnmappedEntry {
    reference: String,
    side: String,
    note: Option<String>,
}

#[derive(Default)]
pub(crate) struct UnmappedSet {
    books: HashMap<String, Option<String>>,
    chapters: HashMap<(String, u16), Option<String>>,
    points: HashMap<Point, Option<String>>,
}

impl UnmappedSet {
    fn add(&mut self, reference: &str, note: Option<String>, maxima: &Maxima) {
        let raw = reference.trim();
        let Some((book, rest)) = raw.split_once(' ') else {
            self.books.entry(raw.to_owned()).or_insert(note);
            return;
        };
        if !rest.contains(':') {
            if let Ok(ch) = rest.parse::<u16>() {
                self.chapters.entry((book.to_owned(), ch)).or_insert(note);
            }
            return;
        }
        if let Ok(span) = Span::parse(raw) {
            if let Ok(pts) = span.expand(maxima) {
                for pt in pts {
                    self.points.entry(pt).or_insert_with(|| note.clone());
                }
            }
        }
    }

    pub fn match_point(&self, p: &Point) -> Option<Option<&str>> {
        if let Some(note) = self.points.get(p) {
            return Some(note.as_deref());
        }
        if !p.part.is_empty() {
            if let Some(note) = self.points.get(&p.whole()) {
                return Some(note.as_deref());
            }
        }
        if let Some(note) = self.chapters.get(&(p.book.clone(), p.chapter)) {
            return Some(note.as_deref());
        }
        if let Some(note) = self.books.get(&p.book) {
            return Some(note.as_deref());
        }
        None
    }
}

#[derive(Default)]
pub(crate) struct Direction {
    pub direct: HashMap<Point, Mapping>,
    pub parts: HashMap<Point, Vec<Mapping>>,
}

impl Direction {
    fn insert_pair(&mut self, src: &Point, dst: &Point, kind: &str, note: &Option<String>) {
        let mapping = Mapping {
            points: vec![dst.clone()],
            kind: kind.to_owned(),
            note: note.clone(),
        };
        if !src.part.is_empty() {
            self.parts.entry(src.whole()).or_default().push(Mapping {
                kind: "partial".into(),
                ..mapping.clone()
            });
        }
        self.direct.entry(src.clone()).or_insert(mapping);
    }
    fn divide(
        &mut self,
        inverse: &mut Direction,
        one: &Point,
        many: &[Point],
        note: &Option<String>,
    ) {
        self.direct.insert(
            one.clone(),
            Mapping {
                points: many.to_vec(),
                kind: "split".into(),
                note: note.clone(),
            },
        );
        for pt in many {
            inverse.direct.entry(pt.clone()).or_insert_with(|| Mapping {
                points: vec![one.clone()],
                kind: "merged".into(),
                note: note.clone(),
            });
        }
    }
}

#[derive(Default)]
pub(crate) struct Node {
    pub parent: Option<String>,
    pub maxima: Maxima,
    pub forward: Direction,
    pub inverse: Direction,
    pub excluded: HashSet<Point>,
    pub absent_in_parent: HashSet<Point>,
    pub omitted_parent: HashSet<Point>,
    pub unmapped_source: UnmappedSet,
    pub unmapped_parent: UnmappedSet,
    pub canon: Option<HashSet<String>>,
    pub bridges: Vec<Span>,
    pub omissions: HashMap<String, Omission>,
}

impl Node {
    fn index_unmapped(&mut self, rows: &[UnmappedEntry], parent: &Maxima) {
        for u in rows {
            if u.side == "both" || u.side == "source" {
                self.unmapped_source
                    .add(&u.reference, u.note.clone(), &self.maxima);
            }
            if u.side == "both" || u.side == "parent" {
                self.unmapped_parent
                    .add(&u.reference, u.note.clone(), parent);
            }
        }
    }

    pub fn in_bounds(&self, p: &Point) -> bool {
        let Some(chapters) = self.maxima.get(&p.book) else {
            return false;
        };
        if p.chapter == 0 || usize::from(p.chapter) > chapters.len() {
            return false;
        }
        let max_v = chapters[usize::from(p.chapter) - 1];
        max_v > 0 && p.verse <= max_v
    }
    fn expand_list(rows: &[Value], maxima: &Maxima) -> Result<HashSet<Point>> {
        let mut pts = HashSet::new();
        for v in rows {
            for pt in Span::parse(v.text()?)?.expand(maxima)? {
                pts.insert(pt);
            }
        }
        Ok(pts)
    }

    pub fn contains_point(set: &HashSet<Point>, p: &Point) -> bool {
        !set.is_empty() && (set.contains(p) || (!p.part.is_empty() && set.contains(&p.whole())))
    }

    fn index(&mut self, rows: &[RuleEntry], parent: &Maxima) -> Result<()> {
        for r in rows {
            let src = Span::parse(&r.source)?.expand(&self.maxima)?;
            let dst = Span::parse(&r.target)?.expand(parent)?;
            let kind = r.kind.as_str();
            if src.len() == dst.len() {
                let kind = if matches!(kind, "parallel_range" | "cross_book") {
                    "renumbered"
                } else {
                    kind
                };
                for (a, b) in src.iter().zip(&dst) {
                    self.forward.insert_pair(a, b, kind, &r.note);
                    self.inverse.insert_pair(b, a, kind, &r.note);
                }
            } else if src.len() == 1 && dst.len() > 1 {
                self.forward
                    .divide(&mut self.inverse, &src[0], &dst, &r.note);
            } else if dst.len() == 1 && src.len() > 1 {
                self.inverse
                    .divide(&mut self.forward, &dst[0], &src, &r.note);
            }
        }
        Ok(())
    }

    pub fn includes(&self, book: &str) -> bool {
        self.canon
            .as_ref()
            .map_or_else(|| self.maxima.contains_key(book), |c| c.contains(book))
    }
}

fn lookup<T>(pool: &[T], index: usize) -> Result<&T> {
    pool.get(index)
        .ok_or_else(|| Error::new("invalid compact table index"))
}

fn format_range(book: &str, chapter: i32, first: i32, last: i32) -> Result<String> {
    if chapter < 1 || first < 0 || last < first {
        return Err(Error::new("compact rule range out of bounds"));
    }
    if first == last {
        Ok(format!("{book} {chapter}:{first}"))
    } else {
        Ok(format!("{book} {chapter}:{first}-{last}"))
    }
}

fn decode_compact_rule(row: &Value) -> Result<RuleEntry> {
    let items = row.array()?;
    match items.len() {
        3 => Ok(RuleEntry {
            source: items[0].text()?.to_owned(),
            target: items[1].text()?.to_owned(),
            kind: items[2].text()?.to_owned(),
            note: None,
        }),
        7 | 8 => {
            let book = items[0].text()?;
            let chapter = items[1].int()?;
            let vs = items[2].int()?;
            let ve = items[3].int()?;
            let co = items[4].int()?;
            let vo = items[5].int()?;
            let kind = items[6].text()?.to_owned();
            let target_book = if items.len() == 8 {
                items[7].text()?
            } else {
                book
            };
            let tc = chapter
                .checked_add(co)
                .ok_or_else(|| Error::new("compact rule chapter overflow"))?;
            let tvs = vs
                .checked_add(vo)
                .ok_or_else(|| Error::new("compact rule verse overflow"))?;
            let tve = ve
                .checked_add(vo)
                .ok_or_else(|| Error::new("compact rule verse overflow"))?;
            Ok(RuleEntry {
                source: format_range(book, chapter, vs, ve)?,
                target: format_range(target_book, tc, tvs, tve)?,
                kind,
                note: None,
            })
        }
        _ => Err(Error::new("invalid compact rule tuple")),
    }
}

fn parse_v1_rules(rows: &[Value]) -> Result<Vec<RuleEntry>> {
    rows.iter()
        .map(|r| {
            Ok(RuleEntry {
                source: r.get("s")?.text()?.to_owned(),
                target: r.get("t")?.text()?.to_owned(),
                kind: r.get("k")?.text()?.to_owned(),
                note: r.string("n")?,
            })
        })
        .collect()
}

fn parse_v1_unmapped(rows: &[Value]) -> Result<Vec<UnmappedEntry>> {
    rows.iter()
        .map(|u| {
            Ok(UnmappedEntry {
                reference: u.get("r")?.text()?.to_owned(),
                side: u.string("s")?.unwrap_or_else(|| "both".to_owned()),
                note: u.string("n")?,
            })
        })
        .collect()
}

fn parse_v2_unmapped(rows: &[Value]) -> Result<Vec<UnmappedEntry>> {
    rows.iter()
        .map(|u| match u {
            Value::String(r) => Ok(UnmappedEntry {
                reference: r.clone(),
                side: "both".to_owned(),
                note: None,
            }),
            Value::Array(items) if items.len() == 2 => Ok(UnmappedEntry {
                reference: items[0].text()?.to_owned(),
                side: items[1].text()?.to_owned(),
                note: None,
            }),
            _ => Err(Error::new("invalid compact unmapped entry")),
        })
        .collect()
}

fn parse_canon(canon: &Value) -> Result<Option<HashSet<String>>> {
    if let Some(books) = canon.opt("books")? {
        Ok(Some(
            books
                .array()?
                .iter()
                .map(|v| Ok(v.text()?.to_owned()))
                .collect::<Result<_>>()?,
        ))
    } else {
        Ok(match canon.get("type")?.text()? {
            "nt_only" => Some(NEW.split_whitespace().map(str::to_owned).collect()),
            "protestant_66" => Some(
                OLD.split_whitespace()
                    .chain(NEW.split_whitespace())
                    .map(str::to_owned)
                    .collect(),
            ),
            _ => None,
        })
    }
}

fn parse_omissions(rows: &[Value]) -> Result<HashMap<String, Omission>> {
    let mut omissions = HashMap::new();
    for om in rows {
        omissions.insert(
            om.get("ref")?.text()?.into(),
            Omission {
                reason: om.get("reason")?.text()?.into(),
                fallback: om.string("fallbackAnchor")?,
                footnote: om
                    .opt("inFootnote")?
                    .map(Value::boolean)
                    .transpose()?
                    .unwrap_or(false),
                note: om.string("note")?,
            },
        );
    }
    Ok(omissions)
}

fn apply_chapter_override(
    maxima: &mut Maxima,
    book: &str,
    chapter: usize,
    count: u16,
) -> Result<()> {
    if chapter == 0 {
        return Err(Error::new("zero override chapter"));
    }
    let counts = Arc::make_mut(maxima.entry(book.to_owned()).or_default());
    if counts.len() < chapter {
        counts.resize(chapter, 0);
    }
    counts[chapter - 1] = count;
    Ok(())
}

fn parse_youversion_from_ext(ext: &Value) -> Result<Option<u32>> {
    let Some(val) = ext.opt("youversion")? else {
        return Ok(None);
    };
    match val {
        Value::Number(s) => match s.parse::<u32>() {
            Ok(id) if id > 0 => Ok(Some(id)),
            _ => Ok(None),
        },
        _ => Ok(None),
    }
}

fn infer_youversion_from_profile_id(id: &str) -> Option<u32> {
    let rest = id.strip_prefix("yvp-")?;
    let (digits, _) = rest.split_once('-')?;
    if digits.is_empty() || !digits.bytes().all(|b| b.is_ascii_digit()) {
        return None;
    }
    digits.parse::<u32>().ok().filter(|&v| v > 0)
}

fn register_youversion(index: &mut HashMap<u32, String>, bible_id: u32, profile_id: &str) {
    let replace = match index.get(&bible_id) {
        None => true,
        Some(existing) => {
            let cand_yvp = profile_id.starts_with("yvp-");
            let exist_yvp = existing.starts_with("yvp-");
            if cand_yvp != exist_yvp {
                cand_yvp
            } else {
                profile_id < existing.as_str()
            }
        }
    };
    if replace {
        index.insert(bible_id, profile_id.to_owned());
    }
}

impl Engine {
    /// Load either a v1 full bundle (`1.0.0`) or a v2 delta-encoded compact bundle (`2.0.0`)
    /// emitted by `tools/build_bundle.py`.
    pub fn from_bundle(input: &str) -> Result<Self> {
        let bundle = json::parse(input)?;
        let version = bundle
            .opt("bundleVersion")?
            .map(Value::text)
            .transpose()?
            .unwrap_or("1.0.0");
        match version {
            "1.0.0" => Self::from_v1(&bundle),
            "2.0.0" => Self::from_v2(&bundle),
            _ => Err(Error::new(format!("unsupported bundle version {version}"))),
        }
    }

    fn from_v1(bundle: &Value) -> Result<Self> {
        let schemes = bundle.get("schemes")?.object()?;
        let mut nodes = HashMap::new();
        let mut youversion_index = HashMap::new();
        for (id, raw) in schemes {
            let mut maxima = Maxima::new();
            for (book, values) in raw.get("maxVerses")?.object()? {
                let counts = values
                    .array()?
                    .iter()
                    .map(Value::count)
                    .collect::<Result<Vec<_>>>()?;
                maxima.insert(book.clone(), Arc::new(counts));
            }
            nodes.insert(
                id.clone(),
                Node {
                    parent: raw.string("basedOn")?,
                    maxima,
                    ..Node::default()
                },
            );
        }
        for (id, raw) in schemes {
            let node = &nodes[id];
            let parent = node.parent.as_ref().unwrap_or(id);
            let maxima = nodes
                .get(parent)
                .ok_or_else(|| Error::new(format!("unknown parent {parent}")))?
                .maxima
                .clone();
            let node = nodes.get_mut(id).unwrap();
            let mappings = parse_v1_rules(raw.list("mappings")?)?;
            node.index(&mappings, &maxima)?;
            node.excluded = Node::expand_list(raw.list("ex")?, &node.maxima)?;
            node.absent_in_parent = Node::expand_list(raw.list("ap")?, &node.maxima)?;
            node.omitted_parent = Node::expand_list(raw.list("op")?, &maxima)?;
            let um = parse_v1_unmapped(raw.list("um")?)?;
            node.index_unmapped(&um, &maxima);
        }
        for (id, raw) in bundle.get("profiles")?.object()? {
            let base = raw.get("base")?.text()?;
            if !schemes.contains_key(base) {
                return Err(Error::new(format!("unknown base {base}")));
            }
            let table = &nodes[base].maxima;
            let mut node = Node {
                parent: Some(base.into()),
                maxima: table.clone(),
                ..Node::default()
            };
            if let Some(mvo) = raw.opt("mvo")? {
                for (book, changes) in mvo.object()? {
                    for (chapter, count) in changes.object()? {
                        let ch: u16 = chapter
                            .parse()
                            .map_err(|_| Error::new("invalid override chapter"))?;
                        apply_chapter_override(
                            &mut node.maxima,
                            book,
                            usize::from(ch),
                            count.count()?,
                        )?;
                    }
                }
            }
            node.canon = parse_canon(raw.get("canon")?)?;
            node.omissions = parse_omissions(raw.list("om")?)?;
            node.bridges = raw
                .list("br")?
                .iter()
                .map(|v| Span::parse(v.text()?))
                .collect::<Result<_>>()?;
            let mo = parse_v1_rules(raw.list("mo")?)?;
            node.index(&mo, table)?;
            let um = parse_v1_unmapped(raw.list("um")?)?;
            node.index_unmapped(&um, table);
            if let Some(ext) = raw.opt("ext")? {
                if let Some(yvp_id) = parse_youversion_from_ext(ext)? {
                    register_youversion(&mut youversion_index, yvp_id, id);
                }
            }
            if nodes.insert(id.clone(), node).is_some() {
                return Err(Error::new(format!("duplicate node {id}")));
            }
        }
        let engine = Self {
            nodes,
            youversion_index,
        };
        for id in schemes.keys() {
            engine.ancestors(id)?;
        }
        Ok(engine)
    }

    fn from_v2(bundle: &Value) -> Result<Self> {
        let tables = bundle.get("tables")?;
        let chapters: Vec<Arc<Vec<u16>>> = tables
            .list("chapters")?
            .iter()
            .map(|v| {
                Ok(Arc::new(
                    v.array()?
                        .iter()
                        .map(Value::count)
                        .collect::<Result<Vec<_>>>()?,
                ))
            })
            .collect::<Result<_>>()?;
        let rules: Vec<RuleEntry> = tables
            .list("rules")?
            .iter()
            .map(decode_compact_rule)
            .collect::<Result<_>>()?;
        let canons: Vec<Option<HashSet<String>>> = tables
            .list("canons")?
            .iter()
            .map(parse_canon)
            .collect::<Result<_>>()?;
        let overrides: Vec<Vec<(usize, u16)>> = tables
            .list("overrides")?
            .iter()
            .map(|v| {
                let pairs = v.array()?;
                if pairs.len() % 2 != 0 {
                    return Err(Error::new("odd-length compact override delta list"));
                }
                let mut ch: usize = 0;
                let mut decoded = Vec::with_capacity(pairs.len() / 2);
                for pair in pairs.chunks_exact(2) {
                    let delta = pair[0].index()?;
                    if delta == 0 {
                        return Err(Error::new("non-positive compact override chapter delta"));
                    }
                    ch = ch
                        .checked_add(delta)
                        .ok_or_else(|| Error::new("compact override chapter overflow"))?;
                    decoded.push((ch, pair[1].count()?));
                }
                Ok(decoded)
            })
            .collect::<Result<_>>()?;
        let mvo_pool: Vec<Vec<(String, usize)>> = tables
            .list("mvo")?
            .iter()
            .map(|v| {
                v.object()?
                    .iter()
                    .map(|(book, idx)| Ok((book.clone(), idx.index()?)))
                    .collect::<Result<_>>()
            })
            .collect::<Result<_>>()?;
        let bridge_refs: Vec<Span> = tables
            .list("bridgeRefs")?
            .iter()
            .map(|v| Span::parse(v.text()?))
            .collect::<Result<_>>()?;
        let br_pool: Vec<Vec<Span>> = tables
            .list("br")?
            .iter()
            .map(|v| {
                v.array()?
                    .iter()
                    .map(|idx| Ok(lookup(&bridge_refs, idx.index()?)?.clone()))
                    .collect::<Result<_>>()
            })
            .collect::<Result<_>>()?;
        let om_pool: Vec<HashMap<String, Omission>> = tables
            .list("om")?
            .iter()
            .map(|v| parse_omissions(v.array()?))
            .collect::<Result<_>>()?;
        let mo_pool: Vec<Vec<RuleEntry>> = tables
            .list("mo")?
            .iter()
            .map(|v| {
                v.array()?
                    .iter()
                    .map(|idx| Ok(lookup(&rules, idx.index()?)?.clone()))
                    .collect::<Result<_>>()
            })
            .collect::<Result<_>>()?;
        let um_pool: Vec<Vec<UnmappedEntry>> = tables
            .list("um")?
            .iter()
            .map(|v| parse_v2_unmapped(v.array()?))
            .collect::<Result<_>>()?;

        let schemes = bundle.get("schemes")?.object()?;
        let mut nodes = HashMap::new();
        let mut youversion_index = HashMap::new();
        for (id, raw) in schemes {
            let mut maxima = Maxima::new();
            for (book, idx) in raw.get("maxVerses")?.object()? {
                maxima.insert(book.clone(), lookup(&chapters, idx.index()?)?.clone());
            }
            nodes.insert(
                id.clone(),
                Node {
                    parent: raw.string("basedOn")?,
                    maxima,
                    ..Node::default()
                },
            );
        }
        for (id, raw) in schemes {
            let node = &nodes[id];
            let parent = node.parent.as_ref().unwrap_or(id);
            let maxima = nodes
                .get(parent)
                .ok_or_else(|| Error::new(format!("unknown parent {parent}")))?
                .maxima
                .clone();
            let mappings: Vec<RuleEntry> = raw
                .list("mappings")?
                .iter()
                .map(|idx| Ok(lookup(&rules, idx.index()?)?.clone()))
                .collect::<Result<_>>()?;
            let node = nodes.get_mut(id).unwrap();
            node.index(&mappings, &maxima)?;
            node.excluded = Node::expand_list(raw.list("ex")?, &node.maxima)?;
            node.absent_in_parent = Node::expand_list(raw.list("ap")?, &node.maxima)?;
            node.omitted_parent = Node::expand_list(raw.list("op")?, &maxima)?;
            let um = parse_v2_unmapped(raw.list("um")?)?;
            node.index_unmapped(&um, &maxima);
        }
        for (id, raw) in bundle.get("profiles")?.object()? {
            let base = raw.get("base")?.text()?;
            if !schemes.contains_key(base) {
                return Err(Error::new(format!("unknown base {base}")));
            }
            let table = &nodes[base].maxima;
            let mut node = Node {
                parent: Some(base.into()),
                maxima: table.clone(),
                canon: lookup(&canons, raw.get("canon")?.index()?)?.clone(),
                ..Node::default()
            };
            if let Some(mvo_idx) = raw.opt("mvo")? {
                for (book, ov_idx) in lookup(&mvo_pool, mvo_idx.index()?)? {
                    for &(ch, count) in lookup(&overrides, *ov_idx)? {
                        apply_chapter_override(&mut node.maxima, book, ch, count)?;
                    }
                }
            }
            if let Some(om_idx) = raw.opt("om")? {
                node.omissions = lookup(&om_pool, om_idx.index()?)?.clone();
            }
            if let Some(br_idx) = raw.opt("br")? {
                node.bridges = lookup(&br_pool, br_idx.index()?)?.clone();
            }
            if let Some(mo_idx) = raw.opt("mo")? {
                node.index(lookup(&mo_pool, mo_idx.index()?)?, table)?;
            }
            if let Some(um_idx) = raw.opt("um")? {
                node.index_unmapped(lookup(&um_pool, um_idx.index()?)?, table);
            }
            let yvp_id = match raw.object()?.get("ext") {
                Some(Value::Null) => None,
                Some(ext) => parse_youversion_from_ext(ext)?,
                None => infer_youversion_from_profile_id(id),
            };
            if let Some(yvp_id) = yvp_id {
                register_youversion(&mut youversion_index, yvp_id, id);
            }
            if nodes.insert(id.clone(), node).is_some() {
                return Err(Error::new(format!("duplicate node {id}")));
            }
        }
        let engine = Self {
            nodes,
            youversion_index,
        };
        for id in schemes.keys() {
            engine.ancestors(id)?;
        }
        Ok(engine)
    }
}
