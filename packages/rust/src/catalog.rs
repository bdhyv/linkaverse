use crate::json::{self, Value};
use crate::reference::{Maxima, Point, Span};
use crate::{Engine, Error, Result};
use std::collections::{HashMap, HashSet};
use std::sync::Arc;

const OLD: &str = "GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL";
const NEW: &str = "MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV";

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
    pub canon: Option<HashSet<String>>,
    pub bridges: Vec<Span>,
    pub omissions: HashMap<String, Omission>,
}

impl Node {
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

    fn index(&mut self, rows: &[Value], parent: &Maxima) -> Result<()> {
        for r in rows {
            let src = Span::parse(r.get("s")?.text()?)?.expand(&self.maxima)?;
            let dst = Span::parse(r.get("t")?.text()?)?.expand(parent)?;
            let note = r.string("n")?;
            let kind = r.get("k")?.text()?;
            if src.len() == dst.len() {
                let kind = if matches!(kind, "parallel_range" | "cross_book") {
                    "renumbered"
                } else {
                    kind
                };
                for (a, b) in src.iter().zip(&dst) {
                    self.forward.insert_pair(a, b, kind, &note);
                    self.inverse.insert_pair(b, a, kind, &note);
                }
            } else if src.len() == 1 && dst.len() > 1 {
                self.forward.divide(&mut self.inverse, &src[0], &dst, &note);
            } else if dst.len() == 1 && src.len() > 1 {
                self.inverse.divide(&mut self.forward, &dst[0], &src, &note);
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

impl Engine {
    /// Load the full v1 packed JSON emitted by tools/build_bundle.py.
    pub fn from_bundle(input: &str) -> Result<Self> {
        let bundle = json::parse(input)?;
        if bundle.get("bundleVersion")?.text()? != "1.0.0" {
            return Err(Error::new("expected a v1 full bundle"));
        }
        let schemes = bundle.get("schemes")?.object()?;
        let mut nodes = HashMap::new();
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
            node.index(raw.list("mappings")?, &maxima)?;
            node.excluded = Node::expand_list(raw.list("ex")?, &node.maxima)?;
            node.absent_in_parent = Node::expand_list(raw.list("ap")?, &node.maxima)?;
            node.omitted_parent = Node::expand_list(raw.list("op")?, &maxima)?;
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
                    let counts = Arc::make_mut(node.maxima.entry(book.clone()).or_default());
                    for (chapter, count) in changes.object()? {
                        let ch: u16 = chapter
                            .parse()
                            .map_err(|_| Error::new("invalid override chapter"))?;
                        if ch == 0 {
                            return Err(Error::new("zero override chapter"));
                        }
                        let ch = usize::from(ch);
                        if counts.len() < ch {
                            counts.resize(ch, 0);
                        }
                        counts[ch - 1] = count.count()?;
                    }
                }
            }
            let canon = raw.get("canon")?;
            node.canon = if let Some(books) = canon.opt("books")? {
                Some(
                    books
                        .array()?
                        .iter()
                        .map(|v| Ok(v.text()?.to_owned()))
                        .collect::<Result<_>>()?,
                )
            } else {
                match canon.get("type")?.text()? {
                    "nt_only" => Some(NEW.split_whitespace().map(str::to_owned).collect()),
                    "protestant_66" => Some(
                        OLD.split_whitespace()
                            .chain(NEW.split_whitespace())
                            .map(str::to_owned)
                            .collect(),
                    ),
                    _ => None,
                }
            };
            for om in raw.list("om")? {
                node.omissions.insert(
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
            node.bridges = raw
                .list("br")?
                .iter()
                .map(|v| Span::parse(v.text()?))
                .collect::<Result<_>>()?;
            node.index(raw.list("mo")?, table)?;
            if nodes.insert(id.clone(), node).is_some() {
                return Err(Error::new(format!("duplicate node {id}")));
            }
        }
        let engine = Self { nodes };
        for id in schemes.keys() {
            engine.ancestors(id)?;
        }
        Ok(engine)
    }
}
