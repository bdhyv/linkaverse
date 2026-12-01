//! Resolve USFM references between Linkaverse schemes and translation profiles.
//! Load the catalog once with [`Engine::from_bundle`] and reuse it across requests.
mod catalog;
mod json;
mod reference;

use catalog::{Direction, Mapping, Node};
use reference::{coalesce, Point, Span};
use std::collections::{HashMap, HashSet};
use std::fmt;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Error(String);

impl Error {
    fn new(message: impl Into<String>) -> Self {
        Self(message.into())
    }
}
impl fmt::Display for Error {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}
impl std::error::Error for Error {}
pub type Result<T> = std::result::Result<T, Error>;

#[derive(Debug, Clone, PartialEq, Eq)]
pub enum Status {
    Exact,
    Renumbered,
    Partial,
    Split,
    Merged,
    Unmapped,
    AbsentCanon,
    AbsentTextualVariant,
}

impl Status {
    pub fn as_str(&self) -> &'static str {
        match self {
            Self::Exact => "exact",
            Self::Renumbered => "renumbered",
            Self::Partial => "partial",
            Self::Split => "split",
            Self::Merged => "merged",
            Self::Unmapped => "unmapped",
            Self::AbsentCanon => "absent_canon",
            Self::AbsentTextualVariant => "absent_textual_variant",
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Hop {
    pub from: String,
    pub to: String,
    pub reference: String,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Fallback {
    pub reference: String,
    pub kind: &'static str,
    pub in_footnote: bool,
}
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Resolution {
    pub source: String,
    pub source_ref: String,
    pub target: String,
    pub status: Status,
    pub targets: Vec<String>,
    pub hops: Vec<Hop>,
    pub fallback: Option<Fallback>,
    pub note: Option<String>,
}

#[derive(Default)]
struct Effects {
    partial: bool,
    split: bool,
    merged: bool,
    note: Option<String>,
}

impl Effects {
    fn observe(&mut self, mapping: &Mapping) {
        match mapping.kind.as_str() {
            "partial" => self.partial = true,
            "split" => self.split = true,
            "merged" => self.merged = true,
            _ => {}
        }
        if self.note.is_none() {
            self.note.clone_from(&mapping.note);
        }
    }
}

impl Direction {
    fn carry_part(&self, p: &Point) -> Option<&Mapping> {
        if p.part.is_empty() {
            return None;
        }
        self.direct
            .get(&p.whole())
            .filter(|m| m.points.len() == 1 && m.points[0].part.is_empty())
    }

    fn translate(&self, points: Vec<Point>, effects: &mut Effects) -> Vec<Point> {
        let mut next = Vec::new();
        for p in points {
            if let Some(m) = self.direct.get(&p) {
                effects.observe(m);
                next.extend_from_slice(&m.points);
            } else if let Some(m) = self.carry_part(&p) {
                // Move a labeled part through a one-to-one whole-verse rule, keeping its label.
                effects.observe(m);
                next.push(Point {
                    part: p.part.clone(),
                    ..m.points[0].clone()
                });
            } else if let Some(parts) = self.parts.get(&p) {
                for m in parts {
                    effects.observe(m);
                    next.extend_from_slice(&m.points);
                }
            } else {
                next.push(p);
            }
        }
        next
    }
}

struct Step<'a> {
    from: &'a str,
    to: &'a str,
    index: &'a Direction,
}

/// In-memory, immutable resolver, shared by all lookups on this catalog.
pub struct Engine {
    nodes: HashMap<String, Node>,
}

impl Engine {
    pub fn available_ids(&self) -> Vec<&str> {
        let mut ids: Vec<_> = self.nodes.keys().map(String::as_str).collect();
        ids.sort_unstable();
        ids
    }

    fn ancestors<'a>(&'a self, id: &'a str) -> Result<Vec<&'a str>> {
        let mut current = Some(id);
        let mut chain = Vec::new();
        while let Some(i) = current {
            if chain.contains(&i) {
                return Err(Error::new(format!("cycle at {i}")));
            }
            chain.push(i);
            current = self
                .nodes
                .get(i)
                .ok_or_else(|| Error::new(format!("unknown scheme or profile {i}")))?
                .parent
                .as_deref();
        }
        Ok(chain)
    }
    fn path<'a>(&'a self, src: &'a str, dst: &'a str) -> Result<Vec<Step<'a>>> {
        let up = self.ancestors(src)?;
        let down = self.ancestors(dst)?;
        let common = up
            .iter()
            .copied()
            .find(|id| down.contains(id))
            .ok_or_else(|| Error::new("no common ancestor"))?;
        let mut steps = Vec::new();
        for pair in up.windows(2).take_while(|pair| pair[0] != common) {
            steps.push(Step {
                from: pair[0],
                to: pair[1],
                index: &self.nodes[pair[0]].forward,
            });
        }
        let below = down.iter().position(|&id| id == common).unwrap();
        for pair in down[..=below].windows(2).rev() {
            steps.push(Step {
                from: pair[1],
                to: pair[0],
                index: &self.nodes[pair[0]].inverse,
            });
        }
        Ok(steps)
    }

    /// Map a single verse or range along its source-to-target ancestry path.
    pub fn resolve(&self, reference: &str, source: &str, target: &str) -> Result<Resolution> {
        let steps = self.path(source, target)?;
        let span = Span::parse(reference)?;
        let mut points = span.expand(&self.nodes[source].maxima)?;
        let mut result = Resolution {
            source: source.into(),
            source_ref: span.to_string(),
            target: target.into(),
            status: Status::Unmapped,
            targets: Vec::new(),
            hops: Vec::new(),
            note: None,
            fallback: None,
        };
        if source == target {
            result.status = Status::Exact;
            result.targets.push(result.source_ref.clone());
            return Ok(result);
        }

        // Section labels can skip letters. Select actual labels on the first applicable edge.
        if span.start.whole() == span.end.whole()
            && !span.start.part.is_empty()
            && !span.end.part.is_empty()
            && span.start != span.end
        {
            points.clear();
            for step in &steps {
                let labels: Vec<_> = step
                    .index
                    .direct
                    .keys()
                    .filter(|p| {
                        p.book == span.start.book
                            && p.chapter == span.start.chapter
                            && p.verse == span.start.verse
                            && !p.part.is_empty()
                    })
                    .collect();
                if !labels.is_empty() {
                    points.extend(
                        labels
                            .into_iter()
                            .filter(|p| span.start.part <= p.part && p.part <= span.end.part)
                            .cloned(),
                    );
                    points.sort_unstable();
                    break;
                }
            }
            if points.first() != Some(&span.start) || points.last() != Some(&span.end) {
                return Ok(result);
            }
        }
        let source_count = points.len();
        let mut effects = Effects::default();
        for step in steps {
            points = step.index.translate(points, &mut effects);
            result.hops.push(Hop {
                from: step.from.into(),
                to: step.to.into(),
                reference: format_spans(&coalesce(&points)).join(", "),
            });
        }
        let node = &self.nodes[target];
        if points.is_empty() {
            return Ok(result);
        }
        if !points.iter().any(|p| node.includes(&p.book)) {
            result.status = Status::AbsentCanon;
            result.note = Some(format!(
                "Book {} is not present in {}.",
                points[0].book, target
            ));
            return Ok(result);
        }

        if !node.omissions.is_empty() {
            let mut first = None;
            points.retain(|p| match node.omissions.get(&p.to_string()) {
                Some(om) => {
                    first.get_or_insert(om);
                    false
                }
                None => true,
            });
            if let Some(om) = first {
                if points.is_empty() {
                    result.status = match om.reason.as_str() {
                        "editorial" => Status::Unmapped,
                        "textual_variant" => Status::AbsentTextualVariant,
                        _ => Status::AbsentCanon,
                    };
                    result.fallback = om.fallback.as_ref().map(|r| Fallback {
                        reference: r.clone(),
                        kind: "surrounding_context",
                        in_footnote: om.footnote,
                    });
                    result.note.clone_from(&om.note);
                    return Ok(result);
                }
                effects.partial = true;
                if effects.note.is_none() {
                    effects.note.clone_from(&om.note);
                }
            }
        }
        result.note = effects.note;
        if let Some(spans) = bridged(&points, &node.bridges) {
            result.status = if effects.partial {
                Status::Partial
            } else {
                Status::Merged
            };
            result.targets = format_spans(&spans);
            return Ok(result);
        }
        let spans = coalesce(&points);
        let unique = points.iter().collect::<HashSet<_>>().len();
        result.status = if effects.partial
            || spans
                .iter()
                .any(|s| !s.start.part.is_empty() || !s.end.part.is_empty())
        {
            Status::Partial
        } else if source_count == 1 && unique > 1 {
            Status::Split
        } else if source_count > 1 && unique < source_count {
            Status::Merged
        } else if effects.split {
            Status::Split
        } else if effects.merged {
            Status::Merged
        } else if spans.len() == 1 && spans[0] == span {
            Status::Exact
        } else {
            Status::Renumbered
        };
        result.targets = format_spans(&spans);
        Ok(result)
    }
}

fn format_spans(spans: &[Span]) -> Vec<String> {
    spans.iter().map(ToString::to_string).collect()
}

fn bridged(points: &[Point], bridges: &[Span]) -> Option<Vec<Span>> {
    if bridges.is_empty() {
        return None;
    }
    let mut seen = HashSet::new();
    let mut plain = Vec::new();
    let mut output = Vec::new();
    for p in points {
        if let Some(bridge) = bridges.iter().find(|span| span.contains_marker(p)) {
            if seen.insert(bridge) {
                output.extend(coalesce(&plain));
                plain.clear();
                output.push(bridge.clone());
            }
        } else {
            plain.push(p.clone());
        }
    }
    if seen.is_empty() {
        return None;
    }
    output.extend(coalesce(&plain));
    Some(output)
}

#[cfg(test)]
mod tests;
