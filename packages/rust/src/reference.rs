use crate::{Error, Result};
use std::collections::{HashMap, HashSet};
use std::fmt;
use std::sync::Arc;

pub(crate) type Maxima = HashMap<String, Arc<Vec<u16>>>;

#[derive(Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub(crate) struct Point {
    pub book: String,
    pub chapter: u16,
    pub verse: u16,
    pub part: String,
}

impl Point {
    pub fn whole(&self) -> Self {
        Self {
            part: String::new(),
            ..self.clone()
        }
    }
}
impl fmt::Display for Point {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(
            f,
            "{} {}:{}{}",
            self.book, self.chapter, self.verse, self.part
        )
    }
}

#[derive(Clone, Debug, PartialEq, Eq, Hash)]
pub(crate) struct Span {
    pub start: Point,
    pub end: Point,
}

impl fmt::Display for Span {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.start)?;
        if self.start != self.end {
            write!(f, "-")?;
            if self.start.chapter != self.end.chapter {
                write!(f, "{}:", self.end.chapter)?;
            }
            write!(f, "{}{}", self.end.verse, self.end.part)?;
        }
        Ok(())
    }
}

fn number(s: &str) -> Result<u16> {
    if !s.bytes().all(|b| b.is_ascii_digit()) {
        return Err(Error::new("invalid coordinate"));
    }
    s.parse().map_err(|_| Error::new("invalid coordinate"))
}

impl Span {
    pub fn parse(raw: &str) -> Result<Self> {
        let (book, coordinates) = raw
            .trim()
            .split_once(char::is_whitespace)
            .ok_or_else(|| Error::new("expected BOOK chapter:verse"))?;
        if book.len() != 3
            || !book
                .bytes()
                .all(|b| b.is_ascii_uppercase() || b.is_ascii_digit())
        {
            return Err(Error::new("invalid book ID"));
        }
        let endpoint = |s: &str, default: Option<u16>| -> Result<Point> {
            let (chapter, vs) = match s.split_once(':') {
                Some((ch, vs)) => (number(ch)?, vs),
                None => (default.ok_or_else(|| Error::new("missing chapter"))?, s),
            };
            if chapter == 0 {
                return Err(Error::new("chapter must be positive"));
            }
            let n = vs.bytes().take_while(u8::is_ascii_digit).count();
            let verse = number(&vs[..n])?;
            let part = &vs[n..];
            if !part.bytes().all(|b| b.is_ascii_lowercase()) {
                return Err(Error::new("invalid verse part"));
            }
            Ok(Point {
                book: book.to_owned(),
                chapter,
                verse,
                part: part.to_owned(),
            })
        };
        let mut ends = coordinates.trim_start().splitn(2, '-');
        let start = endpoint(ends.next().unwrap_or_default(), None)?;
        let end = match ends.next() {
            Some(s) => endpoint(s, Some(start.chapter))?,
            None => start.clone(),
        };
        if (end.chapter, end.verse) < (start.chapter, start.verse)
            || (end.chapter == start.chapter
                && end.verse == start.verse
                && !start.part.is_empty()
                && !end.part.is_empty()
                && end.part < start.part)
        {
            return Err(Error::new("reversed range"));
        }
        Ok(Self { start, end })
    }

    pub fn expand(&self, maxima: &Maxima) -> Result<Vec<Point>> {
        if self.start.chapter != self.end.chapter
            && maxima.get(&self.start.book).map_or(0, |v| v.len()) < usize::from(self.end.chapter)
        {
            return Err(Error::new(format!("missing chapter bounds for {self}")));
        }
        let mut points = Vec::new();
        for chapter in self.start.chapter..=self.end.chapter {
            let first = if chapter == self.start.chapter {
                self.start.verse
            } else {
                1
            };
            let last = if chapter == self.end.chapter {
                self.end.verse
            } else {
                *maxima
                    .get(&self.start.book)
                    .and_then(|v| v.get(usize::from(chapter) - 1))
                    .ok_or_else(|| Error::new(format!("missing chapter bounds for {self}")))?
            };
            for verse in first..=last {
                let part = if chapter == self.start.chapter && verse == self.start.verse {
                    &self.start.part
                } else if chapter == self.end.chapter && verse == self.end.verse {
                    &self.end.part
                } else {
                    ""
                };
                points.push(Point {
                    book: self.start.book.clone(),
                    chapter,
                    verse,
                    part: part.into(),
                });
            }
        }
        Ok(points)
    }
    pub fn contains_marker(&self, p: &Point) -> bool {
        p.book == self.start.book
            && p.chapter == self.start.chapter
            && p.chapter == self.end.chapter
            && (self.start.verse..=self.end.verse).contains(&p.verse)
    }
}

pub(crate) fn coalesce(points: &[Point]) -> Vec<Span> {
    let mut seen = HashSet::new();
    let mut spans: Vec<Span> = Vec::new();
    for p in points {
        if !seen.insert(p) {
            continue;
        }
        if let Some(span) = spans.last_mut() {
            if span.end.book == p.book
                && span.end.chapter == p.chapter
                && span.end.verse.checked_add(1) == Some(p.verse)
                && span.start.part.is_empty()
                && span.end.part.is_empty()
                && p.part.is_empty()
            {
                span.end = p.clone();
                continue;
            }
        }
        spans.push(Span {
            start: p.clone(),
            end: p.clone(),
        });
    }
    spans
}
