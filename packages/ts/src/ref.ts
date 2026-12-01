/** Reference parsing, formatting, expansion, and coalescing for USFM-style Bible coordinates. */

import type { VersePoint, VerseSpan } from "./model.ts";

const SPAN_RE =
  /^(?<book>[A-Z0-9]{3})\s+(?<ch1>\d+):(?<v1>\d+)(?<p1>[a-z]+)?(?:-(?:(?<ch2>\d+):)?(?<v2>\d+)(?<p2>[a-z]+)?)?$/;

export function isSingleVerse(span: VerseSpan): boolean {
  return (
    span.startChapter === span.endChapter &&
    span.startVerse === span.endVerse &&
    span.startPart === span.endPart
  );
}

export function startPoint(span: VerseSpan): VersePoint {
  return {
    book: span.book,
    chapter: span.startChapter,
    verse: span.startVerse,
    part: span.startPart,
  };
}

export function formatPoint(pt: VersePoint): string {
  return `${pt.book} ${pt.chapter}:${pt.verse}${pt.part ?? ""}`;
}

export function pointKey(pt: VersePoint): string {
  return formatPoint(pt);
}

export function basePointKey(pt: VersePoint): string {
  return `${pt.book} ${pt.chapter}:${pt.verse}`;
}

export function formatSpan(span: VerseSpan): string {
  const start = `${span.book} ${span.startChapter}:${span.startVerse}${span.startPart ?? ""}`;
  if (isSingleVerse(span)) {
    return start;
  }
  if (span.startChapter === span.endChapter) {
    return `${start}-${span.endVerse}${span.endPart ?? ""}`;
  }
  return `${start}-${span.endChapter}:${span.endVerse}${span.endPart ?? ""}`;
}

export function parseSpan(raw: string): VerseSpan {
  const text = raw.trim();
  const m = SPAN_RE.exec(text);
  if (!m || !m.groups) {
    throw new Error(`Invalid verse reference: ${JSON.stringify(raw)}`);
  }
  const book = m.groups.book;
  const ch1 = Number.parseInt(m.groups.ch1, 10);
  const v1 = Number.parseInt(m.groups.v1, 10);
  const p1 = m.groups.p1 || undefined;
  if (m.groups.v2 === undefined) {
    return {
      book,
      startChapter: ch1,
      startVerse: v1,
      endChapter: ch1,
      endVerse: v1,
      startPart: p1,
      endPart: p1,
    };
  }
  const ch2 = m.groups.ch2 ? Number.parseInt(m.groups.ch2, 10) : ch1;
  const v2 = Number.parseInt(m.groups.v2, 10);
  const p2 = m.groups.p2 || undefined;
  if (ch2 < ch1 || (ch2 === ch1 && (v2 < v1 || (v2 === v1 && p1 && p2 && p2 < p1)))) {
    throw new Error(`Reversed verse range: ${JSON.stringify(raw)}`);
  }
  return {
    book,
    startChapter: ch1,
    startVerse: v1,
    endChapter: ch2,
    endVerse: v2,
    startPart: p1,
    endPart: p2,
  };
}

export function parsePoint(raw: string): VersePoint {
  const span = parseSpan(raw);
  if (!isSingleVerse(span)) {
    throw new Error(`Expected single verse point, got range: ${JSON.stringify(raw)}`);
  }
  return startPoint(span);
}

export function expandSpanPoints(
  span: VerseSpan,
  maxVerses?: Readonly<Record<string, readonly number[]>>,
): VersePoint[] {
  if (isSingleVerse(span)) {
    return [startPoint(span)];
  }
  if (span.startChapter === span.endChapter) {
    const pts: VersePoint[] = [];
    for (let v = span.startVerse; v <= span.endVerse; v += 1) {
      let part: string | undefined;
      if (v === span.startVerse) part = span.startPart;
      else if (v === span.endVerse) part = span.endPart;
      pts.push({ book: span.book, chapter: span.startChapter, verse: v, part });
    }
    return pts;
  }
  if (!maxVerses || !(span.book in maxVerses)) {
    throw new Error(
      `Cannot expand cross-chapter range ${JSON.stringify(formatSpan(span))} without maxVerses for ${span.book}`,
    );
  }
  const bookChaps = maxVerses[span.book];
  const pts: VersePoint[] = [];
  for (let ch = span.startChapter; ch <= span.endChapter; ch += 1) {
    const chMax = bookChaps[ch - 1];
    const vStart = ch === span.startChapter ? span.startVerse : 1;
    const vEnd = ch === span.endChapter ? span.endVerse : chMax;
    for (let v = vStart; v <= vEnd; v += 1) {
      let part: string | undefined;
      if (ch === span.startChapter && v === span.startVerse) part = span.startPart;
      else if (ch === span.endChapter && v === span.endVerse) part = span.endPart;
      pts.push({ book: span.book, chapter: ch, verse: v, part });
    }
  }
  return pts;
}

export function coalescePoints(points: readonly VersePoint[]): VerseSpan[] {
  if (points.length === 0) {
    return [];
  }
  const deduped: VersePoint[] = [];
  const seen = new Set<string>();
  for (const pt of points) {
    const k = pointKey(pt);
    if (!seen.has(k)) {
      seen.add(k);
      deduped.push(pt);
    }
  }

  const spans: VerseSpan[] = [];
  let curStart = deduped[0];
  let curEnd = deduped[0];
  for (let i = 1; i < deduped.length; i += 1) {
    const nxt = deduped[i];
    const canMerge =
      nxt.book === curEnd.book &&
      nxt.chapter === curEnd.chapter &&
      nxt.verse === curEnd.verse + 1 &&
      curStart.part === undefined &&
      curEnd.part === undefined &&
      nxt.part === undefined;
    if (canMerge) {
      curEnd = nxt;
    } else {
      spans.push({
        book: curStart.book,
        startChapter: curStart.chapter,
        startVerse: curStart.verse,
        endChapter: curEnd.chapter,
        endVerse: curEnd.verse,
        startPart: curStart.part,
        endPart: curEnd.part,
      });
      curStart = nxt;
      curEnd = nxt;
    }
  }
  spans.push({
    book: curStart.book,
    startChapter: curStart.chapter,
    startVerse: curStart.verse,
    endChapter: curEnd.chapter,
    endVerse: curEnd.verse,
    startPart: curStart.part,
    endPart: curEnd.part,
  });
  return spans;
}
