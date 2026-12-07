/** Core data structures for Linkaverse TypeScript runtime. */

export const PROTESTANT_66_BOOKS: ReadonlySet<string> = new Set([
  "GEN", "EXO", "LEV", "NUM", "DEU", "JOS", "JDG", "RUT", "1SA", "2SA",
  "1KI", "2KI", "1CH", "2CH", "EZR", "NEH", "EST", "JOB", "PSA", "PRO",
  "ECC", "SNG", "ISA", "JER", "LAM", "EZK", "DAN", "HOS", "JOL", "AMO",
  "OBA", "JON", "MIC", "NAM", "HAB", "ZEP", "HAG", "ZEC", "MAL",
  "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
  "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
  "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
]);

export const NT_27_BOOKS: ReadonlySet<string> = new Set([
  "MAT", "MRK", "LUK", "JHN", "ACT", "ROM", "1CO", "2CO", "GAL", "EPH",
  "PHP", "COL", "1TH", "2TH", "1TI", "2TI", "TIT", "PHM", "HEB", "JAS",
  "1PE", "2PE", "1JN", "2JN", "3JN", "JUD", "REV",
]);

export interface VersePoint {
  readonly book: string;
  readonly chapter: number;
  readonly verse: number;
  readonly part?: string;
}

export interface VerseSpan {
  readonly book: string;
  readonly startChapter: number;
  readonly startVerse: number;
  readonly endChapter: number;
  readonly endVerse: number;
  readonly startPart?: string;
  readonly endPart?: string;
}

export type MappingKind =
  | "parallel_range"
  | "renumbered"
  | "split"
  | "merged"
  | "partial"
  | "cross_book"
  | "omitted";

export interface MappingRule {
  readonly source: VerseSpan;
  readonly target: VerseSpan;
  readonly kind: MappingKind;
  readonly note?: string;
  readonly provenance?: string;
}

export interface UnmappedRule {
  readonly ref: string;
  readonly side?: "both" | "source" | "parent";
  readonly reason?: "recension_divergence" | "unverified_structural_delta" | "editorial_reordering";
  readonly note?: string;
}

export interface Scheme {
  readonly id: string;
  readonly name: string;
  readonly basedOn: string | null;
  readonly maxVerses: Readonly<Record<string, readonly number[]>>;
  readonly mappings: readonly MappingRule[];
  readonly excludedVerses?: readonly VerseSpan[];
  readonly absentInParent?: readonly VerseSpan[];
  readonly omittedParentVerses?: readonly VerseSpan[];
  readonly unmapped?: readonly UnmappedRule[];
}

export interface Omission {
  readonly ref: string;
  readonly reason: "textual_variant" | "editorial" | "untranslated" | "canon" | "canon_omission" | "translator_omission";
  readonly inFootnote: boolean;
  readonly fallbackAnchor?: string;
  readonly note?: string;
}

export interface TranslationProfile {
  readonly id: string;
  readonly abbreviation: string;
  readonly language: string;
  readonly baseScheme: string;
  readonly canonType: string;
  readonly canonBooks: ReadonlySet<string> | null;
  readonly maxVerseOverrides: Readonly<Record<string, Readonly<Record<number, number>>>>;
  readonly omissions: ReadonlyMap<string, Omission>;
  readonly bridges: readonly VerseSpan[];
  readonly mappingOverrides: readonly MappingRule[];
  readonly unmapped?: readonly UnmappedRule[];
  readonly youversionId?: number;
}

export interface Hop {
  readonly from: string;
  readonly to: string;
  readonly ref: string;
}

export interface FallbackAnchor {
  readonly ref: string;
  readonly kind: "surrounding_context" | "nearest_preceding" | "chapter_start";
  readonly inFootnote: boolean;
}

export type ResolutionStatus =
  | "exact"
  | "renumbered"
  | "split"
  | "merged"
  | "partial"
  | "absent_textual_variant"
  | "absent_canon"
  | "unmapped";

export interface ResolutionResult {
  readonly source: string;
  readonly sourceRef: string;
  readonly target: string;
  readonly status: ResolutionStatus;
  readonly targets: readonly string[];
  readonly fallback?: FallbackAnchor;
  readonly hops: readonly Hop[];
  readonly note?: string;
}
