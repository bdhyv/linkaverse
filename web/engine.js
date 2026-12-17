/** Zero-dependency ES module runtime for Linkaverse packed bundles (browser + Node). */

import { decodeBundle } from "./bundle-codec.js";

const PROTESTANT_66 = new Set([
  "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT", "1SA", "2SA",
  "1KI", "2KI", "1CH", "2CH", "EZR", "NEH", "EST", "JOB", "PSA", "PRO",
  "ECC", "SNG", "ISA", "JER", "LAM", "EZK", "DAN", "HOS", "JOL", "AMO",
  "OBA", "JON", "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL",
  "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
  "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
  "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
]);

const NT_27 = new Set([
  "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
  "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
  "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
]);

const SPAN_RE =
  /^(?<book>[A-Z0-9]{3})\s+(?<ch1>\d+):(?<v1>\d+)(?<p1>[a-z]+)?(?:-(?:(?<ch2>\d+):)?(?<v2>\d+)(?<p2>[a-z]+)?)?$/;

const ID_RE = /^[a-z0-9][a-z0-9_-]*$/;

export function parseSpan(raw) {
  const m = SPAN_RE.exec(String(raw).trim());
  if (!m || !m.groups) throw new Error(`Invalid verse reference: ${raw}`);
  const book = m.groups.book;
  const ch1 = Number.parseInt(m.groups.ch1, 10);
  const v1 = Number.parseInt(m.groups.v1, 10);
  const p1 = m.groups.p1 || undefined;
  if (m.groups.v2 === undefined) {
    return { book, startChapter: ch1, startVerse: v1, endChapter: ch1, endVerse: v1, startPart: p1, endPart: p1 };
  }
  const ch2 = m.groups.ch2 ? Number.parseInt(m.groups.ch2, 10) : ch1;
  const v2 = Number.parseInt(m.groups.v2, 10);
  const p2 = m.groups.p2 || undefined;
  if (ch2 < ch1 || (ch2 === ch1 && (v2 < v1 || (v2 === v1 && p1 && p2 && p2 < p1)))) throw new Error(`Reversed verse range: ${raw}`);
  return { book, startChapter: ch1, startVerse: v1, endChapter: ch2, endVerse: v2, startPart: p1, endPart: p2 };
}

function isSingleVerse(s) {
  return s.startChapter === s.endChapter && s.startVerse === s.endVerse && s.startPart === s.endPart;
}

export function formatPoint(pt) {
  return `${pt.book} ${pt.chapter}:${pt.verse}${pt.part ?? ""}`;
}

function basePointKey(pt) {
  return `${pt.book} ${pt.chapter}:${pt.verse}`;
}

export function formatSpan(s) {
  const start = `${s.book} ${s.startChapter}:${s.startVerse}${s.startPart ?? ""}`;
  if (isSingleVerse(s)) return start;
  if (s.startChapter === s.endChapter) return `${start}-${s.endVerse}${s.endPart ?? ""}`;
  return `${start}-${s.endChapter}:${s.endVerse}${s.endPart ?? ""}`;
}

function expandSpanPoints(span, maxVerses) {
  if (isSingleVerse(span)) {
    return [{ book: span.book, chapter: span.startChapter, verse: span.startVerse, part: span.startPart }];
  }
  if (span.startChapter === span.endChapter) {
    const pts = [];
    for (let v = span.startVerse; v <= span.endVerse; v += 1) {
      const part = v === span.startVerse ? span.startPart : v === span.endVerse ? span.endPart : undefined;
      pts.push({ book: span.book, chapter: span.startChapter, verse: v, part });
    }
    return pts;
  }
  if (!maxVerses || !(span.book in maxVerses)) {
    throw new Error(`Cannot expand cross-chapter range ${formatSpan(span)} without maxVerses for ${span.book}`);
  }
  const chaps = maxVerses[span.book];
  const pts = [];
  for (let ch = span.startChapter; ch <= span.endChapter; ch += 1) {
    const chMax = chaps[ch - 1];
    const vStart = ch === span.startChapter ? span.startVerse : 1;
    const vEnd = ch === span.endChapter ? span.endVerse : chMax;
    for (let v = vStart; v <= vEnd; v += 1) {
      let part;
      if (ch === span.startChapter && v === span.startVerse) part = span.startPart;
      else if (ch === span.endChapter && v === span.endVerse) part = span.endPart;
      pts.push({ book: span.book, chapter: ch, verse: v, part });
    }
  }
  return pts;
}

function coalescePoints(points) {
  if (points.length === 0) return [];
  const deduped = [];
  const seen = new Set();
  for (const pt of points) {
    const k = formatPoint(pt);
    if (!seen.has(k)) {
      seen.add(k);
      deduped.push(pt);
    }
  }
  const spans = [];
  let curStart = deduped[0];
  let curEnd = deduped[0];
  for (let i = 1; i < deduped.length; i += 1) {
    const nxt = deduped[i];
    const canMerge =
      nxt.book === curEnd.book &&
      nxt.chapter === curEnd.chapter &&
      nxt.verse === curEnd.verse + 1 &&
      !curStart.part &&
      !curEnd.part &&
      !nxt.part;
    if (canMerge) {
      curEnd = nxt;
    } else {
      spans.push({
        book: curStart.book, startChapter: curStart.chapter, startVerse: curStart.verse,
        endChapter: curEnd.chapter, endVerse: curEnd.verse, startPart: curStart.part, endPart: curEnd.part,
      });
      curStart = nxt;
      curEnd = nxt;
    }
  }
  spans.push({
    book: curStart.book, startChapter: curStart.chapter, startVerse: curStart.verse,
    endChapter: curEnd.chapter, endVerse: curEnd.verse, startPart: curStart.part, endPart: curEnd.part,
  });
  return spans;
}

export function formatLinkUri(source, sourceRef, target) {
  const enc = (v) =>
    encodeURIComponent(v).replace(/[!'()*]/g, (c) => `%${c.charCodeAt(0).toString(16).toUpperCase()}`);
  const norm = formatSpan(parseSpan(sourceRef));
  const base = `linkaverse:v1/${enc(source)}/${enc(norm)}`;
  return target ? `${base}?target=${enc(target)}` : base;
}

export function parseLinkUri(uri) {
  if (!uri || uri.includes("#")) throw new Error("Invalid Linkaverse URI");
  const idx = uri.indexOf(":");
  if (idx <= 0 || uri.slice(0, idx).toLowerCase() !== "linkaverse") throw new Error("Unsupported scheme");
  const rest = uri.slice(idx + 1);
  if (rest.startsWith("//")) throw new Error("Authority not allowed");
  const qIdx = rest.indexOf("?");
  const pathPart = qIdx >= 0 ? rest.slice(0, qIdx) : rest;
  const queryPart = qIdx >= 0 ? rest.slice(qIdx + 1) : undefined;
  const parts = pathPart.split("/");
  if (parts.length !== 3 || parts[0] !== "v1") throw new Error("Expected linkaverse:v1/<source>/<ref>");
  const source = decodeURIComponent(parts[1]);
  const sourceRef = formatSpan(parseSpan(decodeURIComponent(parts[2])));
  if (!ID_RE.test(source)) throw new Error(`Invalid source ID: ${source}`);
  let target;
  if (queryPart !== undefined) {
    const kv = queryPart.split("=");
    if (kv.length !== 2 || decodeURIComponent(kv[0]) !== "target") throw new Error("Invalid query");
    target = decodeURIComponent(kv[1]);
    if (!ID_RE.test(target)) throw new Error(`Invalid target ID: ${target}`);
  }
  return target ? { version: 1, source, sourceRef, target } : { version: 1, source, sourceRef };
}

// Transport a part label only along a reciprocal whole-verse renumbering.
function wholeRenumber(wholeKey, direct, reverse) {
  const m = direct.get(wholeKey);
  if (!m || !["renumber", "renumbered"].includes(m.kind) || m.points.length !== 1 || m.points[0].part) return;
  const back = reverse.get(formatPoint(m.points[0]));
  if (back && ["renumber", "renumbered"].includes(back.kind) &&
      back.points.length === 1 && formatPoint(back.points[0]) === wholeKey) return m;
}

function pointEntry(pt, direct, reverse) {
  const explicit = direct.get(formatPoint(pt));
  if (explicit || !pt.part) return explicit;
  const whole = wholeRenumber(basePointKey(pt), direct, reverse);
  if (whole) return { points: [{ ...whole.points[0], part: pt.part }], kind: "partial", note: whole.note };
}

class UnmappedSet {
  constructor() {
    this.books = new Map();
    this.chapters = new Map();
    this.points = new Map();
  }

  add(ref, note, maxVerses) {
    const raw = String(ref).trim();
    const sp = raw.indexOf(" ");
    if (sp < 0) {
      if (!this.books.has(raw)) this.books.set(raw, note);
      return;
    }
    const book = raw.slice(0, sp);
    const rest = raw.slice(sp + 1);
    if (!rest.includes(":")) {
      const key = `${book} ${Number.parseInt(rest, 10)}`;
      if (!this.chapters.has(key)) this.chapters.set(key, note);
      return;
    }
    let pts;
    try {
      pts = expandSpanPoints(parseSpan(raw), maxVerses);
    } catch {
      return;
    }
    for (const pt of pts) {
      const k = formatPoint(pt);
      if (!this.points.has(k)) this.points.set(k, note);
    }
  }

  match(pt) {
    const k = formatPoint(pt);
    if (this.points.has(k)) return { matched: true, note: this.points.get(k) };
    if (pt.part) {
      const bk = basePointKey(pt);
      if (this.points.has(bk)) return { matched: true, note: this.points.get(bk) };
    }
    const ck = `${pt.book} ${pt.chapter}`;
    if (this.chapters.has(ck)) return { matched: true, note: this.chapters.get(ck) };
    if (this.books.has(pt.book)) return { matched: true, note: this.books.get(pt.book) };
    return { matched: false };
  }
}

class NodeIndex {
  constructor(nodeId, parentId, maxVerses, rules, profile = null, parentMaxVerses = null, excludedVerses = [], absentInParent = [], omittedParentVerses = [], unmapped = []) {
    this.nodeId = nodeId;
    this.parentId = parentId;
    this.maxVerses = maxVerses;
    this.parentMaxVerses = parentMaxVerses || maxVerses;
    this.profile = profile;
    this.forward = new Map();
    this.inverse = new Map();
    this.forwardParts = new Map();
    this.inverseParts = new Map();
    this.excluded = new Set();
    this.absentInParent = new Set();
    this.omittedParent = new Set();
    this.unmappedSource = new UnmappedSet();
    this.unmappedParent = new UnmappedSet();
    for (const r of rules) this._indexRule(r);
    for (const ref of excludedVerses) {
      for (const pt of expandSpanPoints(parseSpan(ref), this.maxVerses)) this.excluded.add(formatPoint(pt));
    }
    for (const ref of absentInParent) {
      for (const pt of expandSpanPoints(parseSpan(ref), this.maxVerses)) this.absentInParent.add(formatPoint(pt));
    }
    for (const ref of omittedParentVerses) {
      for (const pt of expandSpanPoints(parseSpan(ref), this.parentMaxVerses)) this.omittedParent.add(formatPoint(pt));
    }
    for (const u of unmapped) {
      const side = u.s || "both";
      if (side === "both" || side === "source") this.unmappedSource.add(u.r, u.n, this.maxVerses);
      if (side === "both" || side === "parent") this.unmappedParent.add(u.r, u.n, this.parentMaxVerses);
    }
  }

  inBounds(pt) {
    const chapters = this.maxVerses[pt.book];
    if (!chapters || pt.chapter < 1 || pt.chapter > chapters.length) return false;
    const maxV = chapters[pt.chapter - 1];
    return maxV > 0 && pt.verse <= maxV;
  }

  _inSet(pt, set) {
    if (set.size === 0) return false;
    return set.has(formatPoint(pt)) || (Boolean(pt.part) && set.has(basePointKey(pt)));
  }

  isExcluded(pt) { return this._inSet(pt, this.excluded); }
  isAbsentInParent(pt) { return this._inSet(pt, this.absentInParent); }
  isOmittedParent(pt) { return this._inSet(pt, this.omittedParent); }

  _indexRule(r) {
    let srcPts;
    let dstPts;
    try {
      srcPts = expandSpanPoints(parseSpan(r.s), this.maxVerses);
      dstPts = expandSpanPoints(parseSpan(r.t), this.parentMaxVerses);
    } catch {
      return;
    }
    if (srcPts.length === dstPts.length) {
      for (let i = 0; i < srcPts.length; i += 1) {
        const s = srcPts[i];
        const d = dstPts[i];
        let kind = r.k;
        if (kind === "parallel_range" || kind === "cross_book") kind = "renumbered";
        const sk = formatPoint(s);
        const dk = formatPoint(d);
        if (!this.forward.has(sk)) this.forward.set(sk, { points: [d], kind, note: r.n });
        if (!this.inverse.has(dk)) this.inverse.set(dk, { points: [s], kind, note: r.n });
        if (s.part) {
          const bk = basePointKey(s);
          const list = this.forwardParts.get(bk) || [];
          list.push({ points: [d], kind: "partial", note: r.n });
          this.forwardParts.set(bk, list);
        }
        if (d.part) {
          const bk = basePointKey(d);
          const list = this.inverseParts.get(bk) || [];
          list.push({ points: [s], kind: "partial", note: r.n });
          this.inverseParts.set(bk, list);
        }
      }
    } else if (srcPts.length === 1 && dstPts.length > 1) {
      const s = srcPts[0];
      this.forward.set(formatPoint(s), { points: dstPts, kind: "split", note: r.n });
      for (const d of dstPts) {
        const dk = formatPoint(d);
        if (!this.inverse.has(dk)) this.inverse.set(dk, { points: [s], kind: "merged", note: r.n });
      }
    } else if (srcPts.length > 1 && dstPts.length === 1) {
      const d = dstPts[0];
      for (const s of srcPts) {
        const sk = formatPoint(s);
        if (!this.forward.has(sk)) this.forward.set(sk, { points: [d], kind: "merged", note: r.n });
      }
      this.inverse.set(formatPoint(d), { points: srcPts, kind: "split", note: r.n });
    }
  }
}

function preferYouVersionCandidate(existing, candidate) {
  if (existing === undefined) return true;
  const candYvp = candidate.startsWith("yvp-");
  const existYvp = existing.startsWith("yvp-");
  if (candYvp !== existYvp) return candYvp;
  return candidate < existing;
}

export class LinkaverseBundleEngine {
  constructor(wireBundle) {
    const bundle = decodeBundle(wireBundle);
    this.bundle = bundle;
    this.nodes = new Map();
    this.youversionIndex = new Map();
    const schemes = bundle.schemes || {};
    for (const [sid, sch] of Object.entries(schemes)) {
      const parentMv = sch.basedOn && schemes[sch.basedOn] ? schemes[sch.basedOn].maxVerses : sch.maxVerses;
      this.nodes.set(sid, new NodeIndex(
        sid,
        sch.basedOn || null,
        sch.maxVerses,
        sch.mappings || [],
        null,
        parentMv,
        sch.ex || [],
        sch.ap || [],
        sch.op || [],
        sch.um || [],
      ));
    }
    for (const [pid, raw] of Object.entries(bundle.profiles || {})) {
      const base = schemes[raw.base];
      if (!base) continue;
      const mergedMax = {};
      for (const [book, chaps] of Object.entries(base.maxVerses)) mergedMax[book] = [...chaps];
      for (const [book, ov] of Object.entries(raw.mvo || {})) {
        const chapters = (mergedMax[book] ??= []);
        for (const [chStr, mv] of Object.entries(ov)) {
          const ch = Number(chStr);
          if (!Number.isSafeInteger(ch) || ch < 1) continue;
          while (chapters.length < ch) chapters.push(0);
          chapters[ch - 1] = Number(mv);
        }
      }
      let canonBooks = null;
      if (raw.canon?.books) canonBooks = new Set(raw.canon.books);
      else if (raw.canon?.type === "protestant_66") canonBooks = PROTESTANT_66;
      else if (raw.canon?.type === "nt_only") canonBooks = NT_27;
      const omissions = new Map((raw.om || []).map((o) => [o.ref, o]));
      const bridges = (raw.br || []).map(parseSpan);
      const profile = { ...raw, canonBooks, omissions, bridges };
      this.nodes.set(pid, new NodeIndex(pid, raw.base, mergedMax, raw.mo || [], profile, base.maxVerses, [], [], [], raw.um || []));
      const rawYvp = raw.ext?.youversion;
      if (
        typeof rawYvp === "number" &&
        Number.isSafeInteger(rawYvp) &&
        rawYvp > 0 &&
        preferYouVersionCandidate(this.youversionIndex.get(rawYvp), pid)
      ) {
        this.youversionIndex.set(rawYvp, pid);
      }
    }
  }

  profileIdForYouVersion(bibleId) {
    if (typeof bibleId !== "number" || !Number.isSafeInteger(bibleId) || bibleId <= 0) return undefined;
    return this.youversionIndex.get(bibleId);
  }

  resolveYouVersion(sourceRef, sourceBibleId, targetBibleId) {
    const sourceId = this.profileIdForYouVersion(sourceBibleId);
    if (!sourceId) throw new Error(`Unknown YouVersion Bible ID: ${sourceBibleId}`);
    const targetId = this.profileIdForYouVersion(targetBibleId);
    if (!targetId) throw new Error(`Unknown YouVersion Bible ID: ${targetBibleId}`);
    return this.resolve(sourceRef, sourceId, targetId);
  }

  _ancestors(id) {
    const chain = [];
    const seen = new Set();
    let cur = id;
    while (cur !== null) {
      if (seen.has(cur)) throw new Error(`Cycle at ${cur}`);
      const node = this.nodes.get(cur);
      if (!node) throw new Error(`Unknown ID: ${cur}`);
      seen.add(cur);
      chain.push(cur);
      cur = node.parentId;
    }
    return chain;
  }

  _findPath(src, dst) {
    const sc = this._ancestors(src);
    const dc = this._ancestors(dst);
    const ds = new Set(dc);
    const lca = sc.find((n) => ds.has(n));
    if (!lca) throw new Error(`No common ancestor for ${src} and ${dst}`);
    return { up: sc.slice(0, sc.indexOf(lca)), down: dc.slice(0, dc.indexOf(lca)).reverse() };
  }

  _bookInNode(id, book) {
    const node = this.nodes.get(id);
    if (!node) return false;
    if (node.profile && node.profile.canonBooks) return node.profile.canonBooks.has(book);
    return book in node.maxVerses;
  }

  resolve(sourceRef, sourceId, targetId) {
    const srcNode = this.nodes.get(sourceId);
    if (!srcNode) throw new Error(`Unknown source: ${sourceId}`);
    const targetNode = this.nodes.get(targetId);
    if (!targetNode) throw new Error(`Unknown target: ${targetId}`);

    const srcSpan = parseSpan(sourceRef);
    const normSrc = formatSpan(srcSpan);
    // Validate before expansion can skip an empty chapter or an invalid start.
    const { book, startChapter, startVerse, endChapter, endVerse } = srcSpan;
    if (!this._bookInNode(sourceId, book) ||
        !srcNode.inBounds({ book, chapter: startChapter, verse: startVerse }) ||
        !srcNode.inBounds({ book, chapter: endChapter, verse: endVerse }) ||
        (endChapter > startChapter + 1 &&
          srcNode.maxVerses[book].slice(startChapter, endChapter - 1).some(max => max <= 0))) {
      return { source: sourceId, sourceRef: normSrc, target: targetId, status: "unmapped", targets: [], hops: [] };
    }
    if (sourceId === targetId) {
      return { source: sourceId, sourceRef: normSrc, target: targetId, status: "exact", targets: [normSrc], hops: [] };
    }

    let points = expandSpanPoints(srcSpan, srcNode.maxVerses);
    const { up, down } = this._findPath(sourceId, targetId);
    // Some editions skip section letters. Use only labels recorded on the mapping edge.
    const { startPart, endPart } = srcSpan;
    if (srcSpan.startChapter === srcSpan.endChapter && srcSpan.startVerse === srcSpan.endVerse &&
        startPart && endPart && startPart !== endPart) {
      let prefix = `${srcSpan.book} ${srcSpan.startChapter}:${srcSpan.startVerse}`;
      const edges = [
        ...up.map(id => [this.nodes.get(id).forward, this.nodes.get(id).inverse]),
        ...down.map(id => [this.nodes.get(id).inverse, this.nodes.get(id).forward]),
      ];
      points = [];
      for (const [direct, reverse] of edges) {
        const labels = [...direct.keys()].filter(ref => ref.startsWith(prefix))
          .map(ref => ref.slice(prefix.length)).filter(label => /^[a-z]+$/.test(label)).sort();
        if (labels.length) {
          points = labels.filter(label => startPart <= label && label <= endPart)
            .map(part => ({ book: srcSpan.book, chapter: srcSpan.startChapter, verse: srcSpan.startVerse, part }));
          break;
        }
        if (direct.has(prefix)) {
          const mapping = wholeRenumber(prefix, direct, reverse);
          if (!mapping) break;
          prefix = basePointKey(mapping.points[0]);
        }
      }
      if (!points.length || points[0].part !== startPart || points[points.length - 1].part !== endPart) {
        return { source: sourceId, sourceRef: normSrc, target: targetId, status: "unmapped", targets: [], hops: [] };
      }
    }
    let currentPoints = [...points];
    const hops = [];
    const notes = [];
    const observedKinds = new Set();
    let droppedAbsent = false;
    const unmappedBooks = [];

    if (srcNode.excluded.size > 0) {
      const filtered = currentPoints.filter(pt => !srcNode.isExcluded(pt));
      if (filtered.length !== currentPoints.length) observedKinds.add("partial");
      currentPoints = filtered;
    }

    for (const nid of up) {
      const node = this.nodes.get(nid);
      const next = [];
      for (const pt of currentPoints) {
        const entry = pointEntry(pt, node.forward, node.inverse);
        if (entry) {
          next.push(...entry.points);
          observedKinds.add(entry.kind);
          if (entry.note) notes.push(entry.note);
        } else if (!pt.part && node.forwardParts.has(basePointKey(pt))) {
          for (const pe of node.forwardParts.get(basePointKey(pt))) {
            next.push(...pe.points);
            observedKinds.add(pe.kind);
            if (pe.note) notes.push(pe.note);
          }
        } else if (node.isExcluded(pt)) {
          observedKinds.add("partial");
        } else if (node.isAbsentInParent(pt)) {
          observedKinds.add("partial");
          droppedAbsent = true;
        } else {
          const um = node.unmappedSource.match(pt);
          if (um.matched) {
            observedKinds.add("partial");
            unmappedBooks.push(pt.book);
            if (um.note) notes.push(um.note);
          } else {
            next.push(pt);
          }
        }
      }
      currentPoints = next;
      if (node.parentId) {
        hops.push({ from: nid, to: node.parentId, ref: coalescePoints(currentPoints).map(formatSpan).join(", ") });
      }
    }

    for (const nid of down) {
      const node = this.nodes.get(nid);
      const next = [];
      for (const pt of currentPoints) {
        const entry = pointEntry(pt, node.inverse, node.forward);
        if (entry) {
          next.push(...entry.points);
          observedKinds.add(entry.kind);
          if (entry.note) notes.push(entry.note);
        } else if (!pt.part && node.inverseParts.has(basePointKey(pt))) {
          for (const pe of node.inverseParts.get(basePointKey(pt))) {
            next.push(...pe.points);
            observedKinds.add(pe.kind);
            if (pe.note) notes.push(pe.note);
          }
        } else if (node.isOmittedParent(pt) || node.isExcluded(pt)) {
          observedKinds.add("partial");
          droppedAbsent = true;
        } else {
          const um = node.unmappedParent.match(pt);
          if (um.matched) {
            observedKinds.add("partial");
            unmappedBooks.push(pt.book);
            if (um.note) notes.push(um.note);
          } else {
            next.push(pt);
          }
        }
      }
      currentPoints = next;
      if (node.parentId) {
        hops.push({ from: node.parentId, to: nid, ref: coalescePoints(currentPoints).map(formatSpan).join(", ") });
      }
    }

    if (targetNode.excluded.size > 0) {
      const filtered = currentPoints.filter(pt => !targetNode.isExcluded(pt));
      if (filtered.length !== currentPoints.length) {
        observedKinds.add("partial");
        droppedAbsent = true;
      }
      currentPoints = filtered;
    }

    if (currentPoints.length === 0) {
      if (!droppedAbsent && unmappedBooks.length > 0 && unmappedBooks.every((b) => !this._bookInNode(targetId, b))) {
        return {
          source: sourceId, sourceRef: normSrc, target: targetId, status: "absent_canon", targets: [],
          hops, note: `Book ${unmappedBooks[0]} is not present in ${targetId}.`,
        };
      }
      return {
        source: sourceId,
        sourceRef: normSrc,
        target: targetId,
        status: droppedAbsent && unmappedBooks.length === 0 ? "absent_textual_variant" : "unmapped",
        targets: [],
        hops,
        note: notes[0],
      };
    }

    if (currentPoints.every((pt) => !this._bookInNode(targetId, pt.book))) {
      return {
        source: sourceId, sourceRef: normSrc, target: targetId, status: "absent_canon", targets: [],
        hops, note: `Book ${currentPoints[0].book} is not present in ${targetId}.`,
      };
    }
    const presentPoints = currentPoints.filter((pt) => this._bookInNode(targetId, pt.book));
    if (presentPoints.length !== currentPoints.length) {
      currentPoints = presentPoints;
      observedKinds.add("partial");
    }

    const bridges = targetNode.profile ? targetNode.profile.bridges : [];
    if (targetNode.profile) {
      const prof = targetNode.profile;
      const omitted = [];
      for (const pt of currentPoints) {
        const om = prof.omissions.get(formatPoint(pt));
        if (om) omitted.push(om);
      }
      if (omitted.length > 0 && omitted.length === currentPoints.length) {
        const om = omitted[0];
        return {
          source: sourceId, sourceRef: normSrc, target: targetId,
          status: om.reason === "editorial" ? "unmapped" :
          om.reason === "textual_variant" ? "absent_textual_variant" : "absent_canon",
          targets: [],
          fallback: om.fallbackAnchor
            ? { ref: om.fallbackAnchor, kind: "surrounding_context", inFootnote: Boolean(om.inFootnote) }
            : undefined,
          hops, note: om.note,
        };
      }
      if (omitted.length > 0) {
        const omRefs = new Set(omitted.map((o) => o.ref));
        currentPoints = currentPoints.filter((pt) => !omRefs.has(formatPoint(pt)));
        observedKinds.add("partial");
        if (omitted[0].note) notes.push(omitted[0].note);
      }
    }

    if (bridges.length > 0) {
      const bridged = [];
      const seenB = new Set();
      const plain = [];
      for (const pt of currentPoints) {
        const matched = bridges.find(
          (br) => br.book === pt.book && br.startChapter === pt.chapter && br.endChapter === pt.chapter &&
            br.startVerse <= pt.verse && pt.verse <= br.endVerse,
        );
        if (matched) {
          const key = formatSpan(matched);
          if (!seenB.has(key)) {
            bridged.push(...coalescePoints(plain), matched);
            plain.length = 0;
            seenB.add(key);
          }
        } else if (targetNode.inBounds(pt)) {
          plain.push(pt);
        } else {
          observedKinds.add("partial");
        }
      }
      if (seenB.size > 0) {
        bridged.push(...coalescePoints(plain));
        return {
          source: sourceId, sourceRef: normSrc, target: targetId,
          status: observedKinds.has("partial") ? "partial" : "merged", targets: bridged.map(formatSpan), hops, note: notes[0],
        };
      }
      currentPoints = plain;
    } else {
      const inBoundsPts = currentPoints.filter((pt) => targetNode.inBounds(pt));
      if (inBoundsPts.length !== currentPoints.length) observedKinds.add("partial");
      currentPoints = inBoundsPts;
    }

    const targetSpans = coalescePoints(currentPoints);
    if (targetSpans.length === 0) {
      return { source: sourceId, sourceRef: normSrc, target: targetId, status: "unmapped", targets: [], hops, note: notes[0] };
    }
    const uniqueKeys = new Set(currentPoints.map(formatPoint));
    const formatted = targetSpans.map(formatSpan);
    let status;
    if (observedKinds.has("partial") || targetSpans.some((s) => s.startPart || s.endPart)) status = "partial";
    else if (points.length === 1 && uniqueKeys.size > 1) status = "split";
    else if (points.length > 1 && uniqueKeys.size < points.length) status = "merged";
    else if (observedKinds.has("split")) status = "split";
    else if (observedKinds.has("merged")) status = "merged";
    else if (formatted.length === 1 && formatted[0] === normSrc) status = "exact";
    else status = "renumbered";

    return { source: sourceId, sourceRef: normSrc, target: targetId, status, targets: formatted, hops, note: notes[0] };
  }
}
