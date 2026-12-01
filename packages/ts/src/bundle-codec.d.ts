import type { MappingKind, Omission } from "./model.ts";

interface PackedRule { s: string; t: string; k: MappingKind; n?: string }
interface PackedScheme {
  id: string;
  name: string;
  basedOn: string | null;
  maxVerses: Record<string, number[]>;
  mappings: PackedRule[];
}
interface PackedProfile {
  id: string;
  abbr: string;
  lang: string;
  base: string;
  canon: { type: string; books?: string[] };
  om?: Omission[];
  br?: string[];
  mo?: PackedRule[];
  mvo?: Record<string, Record<string, number>>;
}

export function decodeBundle(wireBundle: unknown): {
  schemes: Record<string, PackedScheme>;
  profiles: Record<string, PackedProfile>;
};
