//! Resolve USFM references between Linkaverse schemes and translation profiles.
//! Load the catalog once with [`Engine::from_bundle`] and reuse it across requests.
mod catalog;
mod json;
mod link;
mod reference;

pub use link::{
    format_link_json, format_link_uri, parse_link_json, parse_link_uri, PassageLink,
};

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
    dropped_absent: bool,
    unmapped_books: Vec<String>,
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
    fn whole_renumber(&self, point: &Point, reverse: &Direction) -> Option<&Mapping> {
        let entry = self.direct.get(point)?;
        let [target] = entry.points.as_slice() else {
            return None;
        };
        if !matches!(entry.kind.as_str(), "renumber" | "renumbered") || !target.part.is_empty() {
            return None;
        }
        let back = reverse.direct.get(target)?;
        (matches!(back.kind.as_str(), "renumber" | "renumbered")
            && back.points.as_slice() == std::slice::from_ref(point))
        .then_some(entry)
    }

    fn translate(
        &self,
        reverse: &Direction,
        node: &Node,
        upward: bool,
        points: Vec<Point>,
        effects: &mut Effects,
    ) -> Vec<Point> {
        let mut next = Vec::new();
        for p in points {
            if let Some(m) = self.direct.get(&p) {
                effects.observe(m);
                next.extend_from_slice(&m.points);
                continue;
            }
            if let Some(parts) = self.parts.get(&p) {
                for m in parts {
                    effects.observe(m);
                    next.extend_from_slice(&m.points);
                }
                continue;
            }
            if !p.part.is_empty() {
                if let Some(m) = self.whole_renumber(&p.whole(), reverse) {
                    effects.observe(m);
                    effects.partial = true;
                    next.push(Point {
                        part: p.part,
                        ..m.points[0].clone()
                    });
                    continue;
                }
            }
            if upward && Node::contains_point(&node.excluded, &p) {
                effects.partial = true;
            } else if upward && Node::contains_point(&node.absent_in_parent, &p) {
                effects.partial = true;
                effects.dropped_absent = true;
            } else if upward {
                if let Some(u_note) = node.unmapped_source.match_point(&p) {
                    effects.partial = true;
                    effects.unmapped_books.push(p.book);
                    if effects.note.is_none() {
                        effects.note = u_note.map(str::to_owned);
                    }
                } else {
                    next.push(p);
                }
            } else if Node::contains_point(&node.omitted_parent, &p)
                || Node::contains_point(&node.excluded, &p)
            {
                effects.partial = true;
                effects.dropped_absent = true;
            } else if let Some(u_note) = node.unmapped_parent.match_point(&p) {
                effects.partial = true;
                effects.unmapped_books.push(p.book);
                if effects.note.is_none() {
                    effects.note = u_note.map(str::to_owned);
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
    reverse: &'a Direction,
    node: &'a Node,
    upward: bool,
}

/// In-memory, immutable resolver, shared by all lookups on this catalog.
pub struct Engine {
    nodes: HashMap<String, Node>,
    youversion_index: HashMap<u32, String>,
}

impl Engine {
    pub fn available_ids(&self) -> Vec<&str> {
        let mut ids: Vec<_> = self.nodes.keys().map(String::as_str).collect();
        ids.sort_unstable();
        ids
    }

    /// Look up the canonical Linkaverse profile ID for a numeric YouVersion Bible ID
    /// (for example, `59` -> `"yvp-59-esv"`).
    pub fn profile_id_for_youversion(&self, bible_id: u32) -> Option<&str> {
        if bible_id == 0 {
            return None;
        }
        self.youversion_index.get(&bible_id).map(String::as_str)
    }

    /// Resolve a verse or range using numeric YouVersion Bible IDs (for example, `59` -> `116`).
    pub fn resolve_youversion(
        &self,
        reference: &str,
        source_bible_id: u32,
        target_bible_id: u32,
    ) -> Result<Resolution> {
        let source = self
            .profile_id_for_youversion(source_bible_id)
            .ok_or_else(|| Error::new(format!("unknown YouVersion Bible ID {source_bible_id}")))?;
        let target = self
            .profile_id_for_youversion(target_bible_id)
            .ok_or_else(|| Error::new(format!("unknown YouVersion Bible ID {target_bible_id}")))?;
        self.resolve(reference, source, target)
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
            let node = &self.nodes[pair[0]];
            steps.push(Step {
                from: pair[0],
                to: pair[1],
                index: &node.forward,
                reverse: &node.inverse,
                node,
                upward: true,
            });
        }
        let below = down.iter().position(|&id| id == common).unwrap();
        for pair in down[..=below].windows(2).rev() {
            let node = &self.nodes[pair[0]];
            steps.push(Step {
                from: pair[1],
                to: pair[0],
                index: &node.inverse,
                reverse: &node.forward,
                node,
                upward: false,
            });
        }
        Ok(steps)
    }

    /// Map a single verse or range along its source-to-target ancestry path.
    pub fn resolve(&self, reference: &str, source: &str, target: &str) -> Result<Resolution> {
        let steps = self.path(source, target)?;
        let span = Span::parse(reference)?;
        let src_node = &self.nodes[source];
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
        // Validate before expansion can skip an empty chapter or an invalid start.
        if !src_node.includes(&span.start.book)
            || !src_node.in_bounds(&span.start)
            || !src_node.in_bounds(&span.end)
            || src_node.maxima[&span.start.book]
                [usize::from(span.start.chapter) - 1..usize::from(span.end.chapter)]
                .contains(&0)
        {
            return Ok(result);
        }
        if source == target {
            result.status = Status::Exact;
            result.targets.push(result.source_ref.clone());
            return Ok(result);
        }

        let mut points = span.expand(&src_node.maxima)?;
        // Section labels can skip letters. Select actual labels on the first applicable edge.
        if span.start.whole() == span.end.whole()
            && !span.start.part.is_empty()
            && !span.end.part.is_empty()
            && span.start != span.end
        {
            points.clear();
            let mut whole = span.start.whole();
            for step in &steps {
                let labels: Vec<_> = step
                    .index
                    .direct
                    .keys()
                    .filter(|p| {
                        p.book == whole.book
                            && p.chapter == whole.chapter
                            && p.verse == whole.verse
                            && !p.part.is_empty()
                    })
                    .collect();
                if !labels.is_empty() {
                    points.extend(
                        labels
                            .into_iter()
                            .filter(|p| span.start.part <= p.part && p.part <= span.end.part)
                            .map(|p| Point {
                                part: p.part.clone(),
                                ..span.start.clone()
                            }),
                    );
                    points.sort_unstable();
                    break;
                }
                if step.index.direct.contains_key(&whole) {
                    let Some(mapping) = step.index.whole_renumber(&whole, step.reverse) else {
                        break;
                    };
                    whole = mapping.points[0].clone();
                }
            }
            if points.first() != Some(&span.start) || points.last() != Some(&span.end) {
                return Ok(result);
            }
        }
        let source_count = points.len();
        let mut effects = Effects::default();
        if !src_node.excluded.is_empty() {
            let before = points.len();
            points.retain(|p| !Node::contains_point(&src_node.excluded, p));
            if points.len() != before {
                effects.partial = true;
            }
        }
        for step in steps {
            points = step
                .index
                .translate(step.reverse, step.node, step.upward, points, &mut effects);
            result.hops.push(Hop {
                from: step.from.into(),
                to: step.to.into(),
                reference: format_spans(&coalesce(&points)).join(", "),
            });
        }
        let node = &self.nodes[target];
        if !node.excluded.is_empty() {
            let before = points.len();
            points.retain(|p| !Node::contains_point(&node.excluded, p));
            if points.len() != before {
                effects.partial = true;
                effects.dropped_absent = true;
            }
        }
        if points.is_empty() {
            if !effects.dropped_absent
                && !effects.unmapped_books.is_empty()
                && effects.unmapped_books.iter().all(|b| !node.includes(b))
            {
                result.status = Status::AbsentCanon;
                result.note = Some(format!(
                    "Book {} is not present in {}.",
                    effects.unmapped_books[0], target
                ));
                return Ok(result);
            }
            result.status = if effects.dropped_absent && effects.unmapped_books.is_empty() {
                Status::AbsentTextualVariant
            } else {
                Status::Unmapped
            };
            result.note = effects.note;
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
        let before_canon = points.len();
        points.retain(|p| node.includes(&p.book));
        if points.len() != before_canon {
            effects.partial = true;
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
        if !node.bridges.is_empty() {
            let mut seen = HashSet::new();
            let mut plain = Vec::new();
            let mut output = Vec::new();
            for p in points {
                if let Some(bridge) = node.bridges.iter().find(|br| br.contains_marker(&p)) {
                    if seen.insert(bridge) {
                        output.extend(coalesce(&plain));
                        plain.clear();
                        output.push(bridge.clone());
                    }
                } else if node.in_bounds(&p) {
                    plain.push(p);
                } else {
                    effects.partial = true;
                }
            }
            if !seen.is_empty() {
                output.extend(coalesce(&plain));
                result.note = effects.note;
                result.status = if effects.partial {
                    Status::Partial
                } else {
                    Status::Merged
                };
                result.targets = format_spans(&output);
                return Ok(result);
            }
            points = plain;
        } else {
            let before_bounds = points.len();
            points.retain(|p| node.in_bounds(p));
            if points.len() != before_bounds {
                effects.partial = true;
            }
        }
        result.note = effects.note;
        if points.is_empty() {
            result.status = Status::Unmapped;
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

#[cfg(test)]
mod tests;
