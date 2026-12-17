/** Multi-hop Bible versification resolver (zero external dependencies). */

import { decodeBundle } from "./bundle-codec.js";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  NT_27_BOOKS,
  PROTESTANT_66_BOOKS,
  type FallbackAnchor,
  type Hop,
  type MappingKind,
  type MappingRule,
  type Omission,
  type ResolutionResult,
  type ResolutionStatus,
  type Scheme,
  type TranslationProfile,
  type UnmappedRule,
  type VersePoint,
  type VerseSpan,
} from "./model.ts";
import {
  basePointKey,
  coalescePoints,
  expandSpanPoints,
  formatPoint,
  formatSpan,
  parseSpan,
  pointKey,
} from "./ref.ts";

interface EdgeEntry {
  readonly points: readonly VersePoint[];
  readonly kind: string;
  readonly note?: string;
}

// Transport a part label only along a reciprocal whole-verse renumbering.
function wholeRenumber(wholeKey: string, direct: Map<string, EdgeEntry>, reverse: Map<string, EdgeEntry>) {
  const m = direct.get(wholeKey);
  if (!m || !["renumber", "renumbered"].includes(m.kind) || m.points.length !== 1 || m.points[0].part) return;
  const back = reverse.get(pointKey(m.points[0]));
  if (back && ["renumber", "renumbered"].includes(back.kind) &&
      back.points.length === 1 && pointKey(back.points[0]) === wholeKey) return m;
}

function pointEntry(pt: VersePoint, direct: Map<string, EdgeEntry>, reverse: Map<string, EdgeEntry>): EdgeEntry | undefined {
  const explicit = direct.get(pointKey(pt));
  if (explicit || !pt.part) return explicit;
  const whole = wholeRenumber(basePointKey(pt), direct, reverse);
  if (whole) return { points: [{ ...whole.points[0], part: pt.part }], kind: "partial", note: whole.note };
}

class UnmappedSet {
  private readonly books = new Map<string, string | undefined>();
  private readonly chapters = new Map<string, string | undefined>();
  private readonly points = new Map<string, string | undefined>();

  add(ref: string, note: string | undefined, maxVerses: Readonly<Record<string, readonly number[]>>): void {
    const raw = ref.trim();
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
    let pts: VersePoint[];
    try {
      pts = expandSpanPoints(parseSpan(raw), maxVerses);
    } catch {
      return;
    }
    for (const pt of pts) {
      const k = pointKey(pt);
      if (!this.points.has(k)) this.points.set(k, note);
    }
  }

  match(pt: VersePoint): { matched: boolean; note?: string } {
    const k = pointKey(pt);
    if (this.points.has(k)) return { matched: true, note: this.points.get(k) };
    if (pt.part !== undefined) {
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
  readonly nodeId: string;
  readonly parentId: string | null;
  readonly maxVerses: Readonly<Record<string, readonly number[]>>;
  readonly parentMaxVerses: Readonly<Record<string, readonly number[]>>;
  readonly profile: TranslationProfile | null;
  readonly forward = new Map<string, EdgeEntry>();
  readonly inverse = new Map<string, EdgeEntry>();
  readonly forwardParts = new Map<string, EdgeEntry[]>();
  readonly inverseParts = new Map<string, EdgeEntry[]>();
  readonly excluded = new Set<string>();
  readonly absentInParent = new Set<string>();
  readonly omittedParent = new Set<string>();
  readonly unmappedSource = new UnmappedSet();
  readonly unmappedParent = new UnmappedSet();

  constructor(
    nodeId: string,
    parentId: string | null,
    maxVerses: Readonly<Record<string, readonly number[]>>,
    rules: readonly MappingRule[],
    profile: TranslationProfile | null = null,
    parentMaxVerses?: Readonly<Record<string, readonly number[]>>,
    excludedVerses: readonly VerseSpan[] = [],
    absentInParent: readonly VerseSpan[] = [],
    omittedParentVerses: readonly VerseSpan[] = [],
    unmapped: readonly UnmappedRule[] = [],
  ) {
    this.nodeId = nodeId;
    this.parentId = parentId;
    this.maxVerses = maxVerses;
    this.parentMaxVerses = parentMaxVerses ?? maxVerses;
    this.profile = profile;
    for (const rule of rules) {
      this.indexRule(rule);
    }
    for (const span of excludedVerses) {
      for (const pt of expandSpanPoints(span, this.maxVerses)) this.excluded.add(pointKey(pt));
    }
    for (const span of absentInParent) {
      for (const pt of expandSpanPoints(span, this.maxVerses)) this.absentInParent.add(pointKey(pt));
    }
    for (const span of omittedParentVerses) {
      for (const pt of expandSpanPoints(span, this.parentMaxVerses)) this.omittedParent.add(pointKey(pt));
    }
    for (const item of unmapped) {
      const side = item.side ?? "both";
      if (side === "both" || side === "source") this.unmappedSource.add(item.ref, item.note, this.maxVerses);
      if (side === "both" || side === "parent") this.unmappedParent.add(item.ref, item.note, this.parentMaxVerses);
    }
  }

  inBounds(pt: VersePoint): boolean {
    const chapters = this.maxVerses[pt.book];
    if (!chapters || pt.chapter < 1 || pt.chapter > chapters.length) return false;
    const maxV = chapters[pt.chapter - 1];
    return maxV > 0 && pt.verse <= maxV;
  }

  private inSet(pt: VersePoint, set: ReadonlySet<string>): boolean {
    if (set.size === 0) return false;
    return set.has(pointKey(pt)) || (pt.part !== undefined && set.has(basePointKey(pt)));
  }

  isExcluded(pt: VersePoint): boolean {
    return this.inSet(pt, this.excluded);
  }

  isAbsentInParent(pt: VersePoint): boolean {
    return this.inSet(pt, this.absentInParent);
  }

  isOmittedParent(pt: VersePoint): boolean {
    return this.inSet(pt, this.omittedParent);
  }

  private indexRule(rule: MappingRule): void {
    let srcPts: VersePoint[];
    let dstPts: VersePoint[];
    try {
      srcPts = expandSpanPoints(rule.source, this.maxVerses);
      dstPts = expandSpanPoints(rule.target, this.parentMaxVerses);
    } catch {
      return;
    }

    if (srcPts.length === dstPts.length) {
      for (let i = 0; i < srcPts.length; i += 1) {
        const s = srcPts[i];
        const d = dstPts[i];
        let kind: string = rule.kind;
        if (kind === "parallel_range" || kind === "cross_book") {
          kind = "renumbered";
        }
        const sk = pointKey(s);
        const dk = pointKey(d);
        if (!this.forward.has(sk)) {
          this.forward.set(sk, { points: [d], kind, note: rule.note });
        }
        if (!this.inverse.has(dk)) {
          this.inverse.set(dk, { points: [s], kind, note: rule.note });
        }
        if (s.part !== undefined) {
          const bk = basePointKey(s);
          const list = this.forwardParts.get(bk) ?? [];
          list.push({ points: [d], kind: "partial", note: rule.note });
          this.forwardParts.set(bk, list);
        }
        if (d.part !== undefined) {
          const bk = basePointKey(d);
          const list = this.inverseParts.get(bk) ?? [];
          list.push({ points: [s], kind: "partial", note: rule.note });
          this.inverseParts.set(bk, list);
        }
      }
    } else if (srcPts.length === 1 && dstPts.length > 1) {
      const s = srcPts[0];
      this.forward.set(pointKey(s), { points: dstPts, kind: "split", note: rule.note });
      for (const d of dstPts) {
        const dk = pointKey(d);
        if (!this.inverse.has(dk)) {
          this.inverse.set(dk, { points: [s], kind: "merged", note: rule.note });
        }
      }
    } else if (srcPts.length > 1 && dstPts.length === 1) {
      const d = dstPts[0];
      for (const s of srcPts) {
        const sk = pointKey(s);
        if (!this.forward.has(sk)) {
          this.forward.set(sk, { points: [d], kind: "merged", note: rule.note });
        }
      }
      this.inverse.set(pointKey(d), { points: srcPts, kind: "split", note: rule.note });
    }
  }
}

function defaultRepoRoot(): string {
  const here = path.dirname(fileURLToPath(import.meta.url));
  return path.resolve(here, "..", "..", "..");
}

interface RawSchemeJson {
  id: string;
  name: string;
  basedOn?: string | null;
  maxVerses: Record<string, number[]>;
  mappings?: Array<{
    source: string;
    target: string;
    kind: MappingKind;
    note?: string;
    provenance?: string;
  }>;
  excludedVerses?: string[];
  absentInParent?: string[];
  omittedParentVerses?: string[];
  unmapped?: UnmappedRule[];
}

interface RawProfileJson {
  id: string;
  abbreviation: string;
  language: string;
  baseScheme: string;
  canon: { type: string; books?: string[] };
  maxVerseOverrides?: Record<string, Record<string, number>>;
  omissions?: Array<{
    ref: string;
    reason: Omission["reason"];
    inFootnote?: boolean;
    fallbackAnchor?: string;
    note?: string;
  }>;
  bridges?: string[];
  mappingOverrides?: Array<{
    source: string;
    target: string;
    kind: MappingKind;
    note?: string;
  }>;
  unmapped?: UnmappedRule[];
  externalIds?: { youversion?: number };
}

function preferYouVersionCandidate(existing: string | undefined, candidate: string): boolean {
  if (existing === undefined) return true;
  const candYvp = candidate.startsWith("yvp-");
  const existYvp = existing.startsWith("yvp-");
  if (candYvp !== existYvp) return candYvp;
  return candidate < existing;
}

export class LinkaverseEngine {
  readonly schemes: ReadonlyMap<string, Scheme>;
  readonly profiles: ReadonlyMap<string, TranslationProfile>;
  private readonly nodes = new Map<string, NodeIndex>();
  private readonly youversionIndex = new Map<number, string>();

  constructor(
    schemes: ReadonlyMap<string, Scheme>,
    profiles: ReadonlyMap<string, TranslationProfile>,
  ) {
    this.schemes = schemes;
    this.profiles = profiles;

    for (const [sid, scheme] of schemes) {
      const parentMv =
        scheme.basedOn && schemes.has(scheme.basedOn)
          ? schemes.get(scheme.basedOn)!.maxVerses
          : scheme.maxVerses;
      this.nodes.set(
        sid,
        new NodeIndex(
          sid,
          scheme.basedOn,
          scheme.maxVerses,
          scheme.mappings,
          null,
          parentMv,
          scheme.excludedVerses ?? [],
          scheme.absentInParent ?? [],
          scheme.omittedParentVerses ?? [],
          scheme.unmapped ?? [],
        ),
      );
    }

    for (const [pid, profile] of profiles) {
      const base = schemes.get(profile.baseScheme);
      if (!base) {
        throw new Error(`Profile ${pid} references unknown baseScheme ${profile.baseScheme}`);
      }
      const mergedMax: Record<string, number[]> = {};
      for (const [book, chaps] of Object.entries(base.maxVerses)) {
        mergedMax[book] = [...chaps];
      }
      for (const [book, overrides] of Object.entries(profile.maxVerseOverrides)) {
        const chapters = (mergedMax[book] ??= []);
        for (const [chStr, mv] of Object.entries(overrides)) {
          const ch = Number(chStr);
          if (!Number.isSafeInteger(ch) || ch < 1) continue;
          while (chapters.length < ch) chapters.push(0);
          chapters[ch - 1] = mv;
        }
      }
      this.nodes.set(
        pid,
        new NodeIndex(
          pid,
          profile.baseScheme,
          mergedMax,
          profile.mappingOverrides,
          profile,
          base.maxVerses,
          [],
          [],
          [],
          profile.unmapped ?? [],
        ),
      );
      if (
        typeof profile.youversionId === "number" &&
        Number.isSafeInteger(profile.youversionId) &&
        profile.youversionId > 0 &&
        preferYouVersionCandidate(this.youversionIndex.get(profile.youversionId), pid)
      ) {
        this.youversionIndex.set(profile.youversionId, pid);
      }
    }
  }

  static fromDirectories(schemesDir?: string, profilesDir?: string): LinkaverseEngine {
    const root = defaultRepoRoot();
    const sDir = schemesDir ?? path.join(root, "data", "compiled", "schemes");
    const pDir = profilesDir ?? path.join(root, "registry", "profiles");

    function* readDirectory<T>(dir: string): Iterable<T> {
      for (const name of fs.readdirSync(dir).filter(name => name.endsWith(".json")).sort()) {
        yield JSON.parse(fs.readFileSync(path.join(dir, name), "utf-8")) as T;
      }
    }
    return this.fromRecords(readDirectory<RawSchemeJson>(sDir),
      fs.existsSync(pDir) ? readDirectory<RawProfileJson>(pDir) : []);
  }

  static fromBundle(wireBundle: unknown): LinkaverseEngine {
    const packed = decodeBundle(wireBundle);
    const expandRule = (rule: { s: string; t: string; k: MappingKind; n?: string }) =>
      ({ source: rule.s, target: rule.t, kind: rule.k, note: rule.n });
    const expandUnmapped = (u: { r: string; s?: "both" | "source" | "parent"; n?: string }): UnmappedRule =>
      ({ ref: u.r, side: u.s ?? "both", note: u.n });
    const schemes = Object.values(packed.schemes).map(s => ({
      ...s,
      mappings: s.mappings.map(expandRule),
      excludedVerses: s.ex,
      absentInParent: s.ap,
      omittedParentVerses: s.op,
      unmapped: s.um?.map(expandUnmapped),
    }));
    const profiles = Object.values(packed.profiles).map(p => ({
      id: p.id, abbreviation: p.abbr, language: p.lang, baseScheme: p.base, canon: p.canon,
      omissions: p.om, bridges: p.br, maxVerseOverrides: p.mvo, mappingOverrides: p.mo?.map(expandRule),
      unmapped: p.um?.map(expandUnmapped), externalIds: p.ext,
    }));
    return this.fromRecords(schemes, profiles);
  }

  private static fromRecords(schemeRecords: Iterable<RawSchemeJson>, profileRecords: Iterable<RawProfileJson>): LinkaverseEngine {
    const schemes = new Map<string, Scheme>();
    for (const raw of schemeRecords) {
      const rules: MappingRule[] = [];
      for (const r of raw.mappings ?? []) {
        try {
          rules.push({
            source: parseSpan(r.source),
            target: parseSpan(r.target),
            kind: r.kind,
            note: r.note,
            provenance: r.provenance,
          });
        } catch {
          continue;
        }
      }
      schemes.set(raw.id, {
        id: raw.id,
        name: raw.name,
        basedOn: raw.basedOn ?? null,
        maxVerses: raw.maxVerses,
        mappings: rules,
        excludedVerses: (raw.excludedVerses ?? []).map(parseSpan),
        absentInParent: (raw.absentInParent ?? []).map(parseSpan),
        omittedParentVerses: (raw.omittedParentVerses ?? []).map(parseSpan),
        unmapped: raw.unmapped ?? [],
      });
    }

    const profiles = new Map<string, TranslationProfile>();
    for (const raw of profileRecords) {
      let canonBooks: ReadonlySet<string> | null = null;
      if (raw.canon.books) {
        canonBooks = new Set(raw.canon.books);
      } else if (raw.canon.type === "protestant_66") {
        canonBooks = PROTESTANT_66_BOOKS;
      } else if (raw.canon.type === "nt_only") {
        canonBooks = NT_27_BOOKS;
      }

      const omissions = new Map<string, Omission>();
      for (const o of raw.omissions ?? []) {
        omissions.set(o.ref, {
          ref: o.ref,
          reason: o.reason,
          inFootnote: Boolean(o.inFootnote),
          fallbackAnchor: o.fallbackAnchor,
          note: o.note,
        });
      }

      const bridges = (raw.bridges ?? []).map((b) => parseSpan(b));
      const mappingOverrides: MappingRule[] = (raw.mappingOverrides ?? []).map((r) => ({
        source: parseSpan(r.source),
        target: parseSpan(r.target),
        kind: r.kind,
        note: r.note,
      }));
      const maxVerseOverrides: Record<string, Record<number, number>> = {};
      for (const [book, chMap] of Object.entries(raw.maxVerseOverrides ?? {})) {
        maxVerseOverrides[book] = {};
        for (const [ch, mv] of Object.entries(chMap)) {
          maxVerseOverrides[book][Number(ch)] = Number(mv);
        }
      }

      const rawYvp = raw.externalIds?.youversion;
      const youversionId =
        typeof rawYvp === "number" && Number.isSafeInteger(rawYvp) && rawYvp > 0
          ? rawYvp
          : undefined;

      profiles.set(raw.id, {
        id: raw.id,
        abbreviation: raw.abbreviation,
        language: raw.language,
        baseScheme: raw.baseScheme,
        canonType: raw.canon.type,
        canonBooks,
        maxVerseOverrides,
        omissions,
        bridges,
        mappingOverrides,
        unmapped: raw.unmapped ?? [],
        youversionId,
      });
    }

    return new LinkaverseEngine(schemes, profiles);
  }

  availableIds(): string[] {
    return [...this.nodes.keys()].sort();
  }

  profileIdForYouVersion(bibleId: number): string | undefined {
    if (!Number.isSafeInteger(bibleId) || bibleId <= 0) return undefined;
    return this.youversionIndex.get(bibleId);
  }

  resolveYouVersion(
    sourceRef: string,
    sourceBibleId: number,
    targetBibleId: number,
  ): ResolutionResult {
    const sourceId = this.profileIdForYouVersion(sourceBibleId);
    if (!sourceId) throw new Error(`Unknown YouVersion Bible ID: ${sourceBibleId}`);
    const targetId = this.profileIdForYouVersion(targetBibleId);
    if (!targetId) throw new Error(`Unknown YouVersion Bible ID: ${targetBibleId}`);
    return this.resolve(sourceRef, sourceId, targetId);
  }

  private ancestors(nodeId: string): string[] {
    const chain: string[] = [];
    const seen = new Set<string>();
    let cur: string | null = nodeId;
    while (cur !== null) {
      if (seen.has(cur)) {
        throw new Error(`Cycle detected in scheme hierarchy at ${cur}`);
      }
      const node = this.nodes.get(cur);
      if (!node) {
        throw new Error(`Unknown scheme or profile: ${cur}`);
      }
      seen.add(cur);
      chain.push(cur);
      cur = node.parentId;
    }
    return chain;
  }

  private findPath(sourceId: string, targetId: string): { up: string[]; down: string[] } {
    const srcChain = this.ancestors(sourceId);
    const dstChain = this.ancestors(targetId);
    const dstSet = new Set(dstChain);
    const lca = srcChain.find((n) => dstSet.has(n));
    if (!lca) {
      throw new Error(`No shared ancestor between ${sourceId} and ${targetId}`);
    }
    const up = srcChain.slice(0, srcChain.indexOf(lca));
    const down = dstChain.slice(0, dstChain.indexOf(lca)).reverse();
    return { up, down };
  }

  private bookInNode(nodeId: string, book: string): boolean {
    const node = this.nodes.get(nodeId);
    if (!node) return false;
    if (node.profile && node.profile.canonBooks !== null) {
      return node.profile.canonBooks.has(book);
    }
    return book in node.maxVerses;
  }

  resolve(sourceRef: string, sourceId: string, targetId: string): ResolutionResult {
    const srcNode = this.nodes.get(sourceId);
    if (!srcNode) throw new Error(`Unknown source scheme/profile: ${sourceId}`);
    const targetNode = this.nodes.get(targetId);
    if (!targetNode) throw new Error(`Unknown target scheme/profile: ${targetId}`);

    const srcSpan = parseSpan(sourceRef);
    const normSrc = formatSpan(srcSpan);
    // Validate before expansion can skip an empty chapter or an invalid start.
    const { book, startChapter, startVerse, endChapter, endVerse } = srcSpan;
    if (!this.bookInNode(sourceId, book) ||
        !srcNode.inBounds({ book, chapter: startChapter, verse: startVerse }) ||
        !srcNode.inBounds({ book, chapter: endChapter, verse: endVerse }) ||
        (endChapter > startChapter + 1 &&
          srcNode.maxVerses[book].slice(startChapter, endChapter - 1).some(max => max <= 0))) {
      return { source: sourceId, sourceRef: normSrc, target: targetId, status: "unmapped", targets: [], hops: [] };
    }

    if (sourceId === targetId) {
      return {
        source: sourceId,
        sourceRef: normSrc,
        target: targetId,
        status: "exact",
        targets: [normSrc],
        hops: [],
      };
    }

    let points = expandSpanPoints(srcSpan, srcNode.maxVerses);
    const { up, down } = this.findPath(sourceId, targetId);
    // Some editions skip section letters. Use only labels recorded on the mapping edge.
    const { startPart, endPart } = srcSpan;
    if (srcSpan.startChapter === srcSpan.endChapter && srcSpan.startVerse === srcSpan.endVerse &&
        startPart && endPart && startPart !== endPart) {
      let prefix = `${srcSpan.book} ${srcSpan.startChapter}:${srcSpan.startVerse}`;
      const edges = [
        ...up.map(id => [this.nodes.get(id)!.forward, this.nodes.get(id)!.inverse]),
        ...down.map(id => [this.nodes.get(id)!.inverse, this.nodes.get(id)!.forward]),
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
    let currentPoints: VersePoint[] = [...points];
    const hops: Hop[] = [];
    const notes: string[] = [];
    const observedKinds = new Set<string>();
    let droppedAbsent = false;
    const unmappedBooks: string[] = [];

    if (srcNode.excluded.size > 0) {
      const filtered = currentPoints.filter((pt) => !srcNode.isExcluded(pt));
      if (filtered.length !== currentPoints.length) observedKinds.add("partial");
      currentPoints = filtered;
    }

    // Upward hops: child -> parent
    for (const nodeId of up) {
      const node = this.nodes.get(nodeId)!;
      const nextPoints: VersePoint[] = [];
      for (const pt of currentPoints) {
        const entry = pointEntry(pt, node.forward, node.inverse);
        if (entry) {
          nextPoints.push(...entry.points);
          observedKinds.add(entry.kind);
          if (entry.note) notes.push(entry.note);
        } else if (pt.part === undefined && node.forwardParts.has(basePointKey(pt))) {
          for (const partEntry of node.forwardParts.get(basePointKey(pt))!) {
            nextPoints.push(...partEntry.points);
            observedKinds.add(partEntry.kind);
            if (partEntry.note) notes.push(partEntry.note);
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
            nextPoints.push(pt);
          }
        }
      }
      currentPoints = nextPoints;
      if (node.parentId !== null) {
        const hopSpans = coalescePoints(currentPoints);
        hops.push({
          from: nodeId,
          to: node.parentId,
          ref: hopSpans.map(formatSpan).join(", "),
        });
      }
    }

    // Downward hops: parent -> child
    for (const nodeId of down) {
      const node = this.nodes.get(nodeId)!;
      const nextPoints: VersePoint[] = [];
      for (const pt of currentPoints) {
        const entry = pointEntry(pt, node.inverse, node.forward);
        if (entry) {
          nextPoints.push(...entry.points);
          observedKinds.add(entry.kind);
          if (entry.note) notes.push(entry.note);
        } else if (pt.part === undefined && node.inverseParts.has(basePointKey(pt))) {
          for (const partEntry of node.inverseParts.get(basePointKey(pt))!) {
            nextPoints.push(...partEntry.points);
            observedKinds.add(partEntry.kind);
            if (partEntry.note) notes.push(partEntry.note);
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
            nextPoints.push(pt);
          }
        }
      }
      currentPoints = nextPoints;
      if (node.parentId !== null) {
        const hopSpans = coalescePoints(currentPoints);
        hops.push({
          from: node.parentId,
          to: nodeId,
          ref: hopSpans.map(formatSpan).join(", "),
        });
      }
    }

    if (targetNode.excluded.size > 0) {
      const filtered = currentPoints.filter((pt) => !targetNode.isExcluded(pt));
      if (filtered.length !== currentPoints.length) {
        observedKinds.add("partial");
        droppedAbsent = true;
      }
      currentPoints = filtered;
    }

    if (currentPoints.length === 0) {
      if (!droppedAbsent && unmappedBooks.length > 0 && unmappedBooks.every((b) => !this.bookInNode(targetId, b))) {
        return {
          source: sourceId,
          sourceRef: normSrc,
          target: targetId,
          status: "absent_canon",
          targets: [],
          hops,
          note: `Book ${unmappedBooks[0]} is not present in ${targetId}.`,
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

    // Target canon check
    if (currentPoints.every((pt) => !this.bookInNode(targetId, pt.book))) {
      return {
        source: sourceId,
        sourceRef: normSrc,
        target: targetId,
        status: "absent_canon",
        targets: [],
        hops,
        note: `Book ${currentPoints[0].book} is not present in ${targetId}.`,
      };
    }
    const presentPoints = currentPoints.filter((pt) => this.bookInNode(targetId, pt.book));
    if (presentPoints.length !== currentPoints.length) {
      currentPoints = presentPoints;
      observedKinds.add("partial");
    }

    // Target profile omissions
    const bridges = targetNode.profile !== null ? targetNode.profile.bridges : [];
    if (targetNode.profile !== null) {
      const prof = targetNode.profile;
      const omittedMatches: Omission[] = [];
      for (const pt of currentPoints) {
        const om = prof.omissions.get(formatPoint(pt));
        if (om) omittedMatches.push(om);
      }
      if (omittedMatches.length > 0 && omittedMatches.length === currentPoints.length) {
        const om = omittedMatches[0];
        const fallback: FallbackAnchor | undefined = om.fallbackAnchor
          ? {
              ref: om.fallbackAnchor,
              kind: "surrounding_context",
              inFootnote: om.inFootnote,
            }
          : undefined;
        const status: ResolutionStatus =
          om.reason === "editorial" ? "unmapped" :
          om.reason === "textual_variant" ? "absent_textual_variant" : "absent_canon";
        return {
          source: sourceId,
          sourceRef: normSrc,
          target: targetId,
          status,
          targets: [],
          fallback,
          hops,
          note: om.note,
        };
      }
      if (omittedMatches.length > 0) {
        const omittedRefs = new Set(omittedMatches.map((om) => om.ref));
        currentPoints = currentPoints.filter((pt) => !omittedRefs.has(formatPoint(pt)));
        observedKinds.add("partial");
        if (omittedMatches[0].note) {
          notes.push(omittedMatches[0].note);
        }
      }
    }

    // Target verse bridges alongside target chapter bounds integrity
    if (bridges.length > 0) {
      const bridgedSpans: VerseSpan[] = [];
      const seenBridges = new Set<string>();
      const plain: VersePoint[] = [];
      for (const pt of currentPoints) {
        const matched = bridges.find(
          (br) =>
            br.book === pt.book &&
            br.startChapter === pt.chapter &&
            br.endChapter === pt.chapter &&
            br.startVerse <= pt.verse &&
            pt.verse <= br.endVerse,
        );
        if (matched) {
          const key = formatSpan(matched);
          if (!seenBridges.has(key)) {
            bridgedSpans.push(...coalescePoints(plain), matched);
            plain.length = 0;
            seenBridges.add(key);
          }
        } else if (targetNode.inBounds(pt)) {
          plain.push(pt);
        } else {
          observedKinds.add("partial");
        }
      }
      if (seenBridges.size > 0) {
        bridgedSpans.push(...coalescePoints(plain));
        return {
          source: sourceId,
          sourceRef: normSrc,
          target: targetId,
          status: observedKinds.has("partial") ? "partial" : "merged",
          targets: bridgedSpans.map(formatSpan),
          hops,
          note: notes[0],
        };
      }
      currentPoints = plain;
    } else {
      const inBoundsPts = currentPoints.filter((pt) => targetNode.inBounds(pt));
      if (inBoundsPts.length !== currentPoints.length) {
        observedKinds.add("partial");
      }
      currentPoints = inBoundsPts;
    }

    const targetSpans = coalescePoints(currentPoints);
    if (targetSpans.length === 0) {
      return {
        source: sourceId,
        sourceRef: normSrc,
        target: targetId,
        status: "unmapped",
        targets: [],
        hops,
        note: notes[0],
      };
    }

    const uniqueTargetKeys = new Set(currentPoints.map(pointKey));
    const formattedTargets = targetSpans.map(formatSpan);

    let status: ResolutionStatus;
    if (
      observedKinds.has("partial") ||
      targetSpans.some((s) => s.startPart !== undefined || s.endPart !== undefined)
    ) {
      status = "partial";
    } else if (points.length === 1 && uniqueTargetKeys.size > 1) {
      status = "split";
    } else if (points.length > 1 && uniqueTargetKeys.size < points.length) {
      status = "merged";
    } else if (observedKinds.has("split")) {
      status = "split";
    } else if (observedKinds.has("merged")) {
      status = "merged";
    } else if (formattedTargets.length === 1 && formattedTargets[0] === normSrc) {
      status = "exact";
    } else {
      status = "renumbered";
    }

    return {
      source: sourceId,
      sourceRef: normSrc,
      target: targetId,
      status,
      targets: formattedTargets,
      hops,
      note: notes[0],
    };
  }
}
