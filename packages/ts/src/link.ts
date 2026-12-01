/** Linkaverse v1 passage link URI and JSON request codec (spec/link-format.md). */

import { formatSpan, parseSpan } from "./ref.ts";

const ID_RE = /^[a-z0-9][a-z0-9_-]*$/;
const BAD_PERCENT_RE = /%(?![0-9A-Fa-f]{2})/;

export interface PassageLink {
  readonly version: 1;
  readonly source: string;
  readonly sourceRef: string;
  readonly target?: string;
}

function encodeRfc3986(value: string): string {
  return encodeURIComponent(value).replace(
    /[!'()*]/g,
    (ch) => `%${ch.charCodeAt(0).toString(16).toUpperCase()}`,
  );
}

function decodeComponent(raw: string, label: string): string {
  if (BAD_PERCENT_RE.test(raw)) {
    throw new Error(`Malformed percent-escape in ${label}`);
  }
  try {
    return decodeURIComponent(raw);
  } catch {
    throw new Error(`Invalid UTF-8 percent-encoding in ${label}`);
  }
}

function validateLink(source: string, sourceRef: string, target?: string): PassageLink {
  if (typeof source !== "string" || !ID_RE.test(source)) {
    throw new Error(`Invalid source ID: ${JSON.stringify(source)}`);
  }
  if (typeof sourceRef !== "string") {
    throw new Error("sourceRef must be a string");
  }
  const normalized = formatSpan(parseSpan(sourceRef));
  if (normalized !== sourceRef) {
    throw new Error(
      `sourceRef must be normalized (expected ${JSON.stringify(normalized)}, got ${JSON.stringify(sourceRef)})`,
    );
  }
  if (target !== undefined) {
    if (typeof target !== "string" || !ID_RE.test(target)) {
      throw new Error(`Invalid target ID: ${JSON.stringify(target)}`);
    }
    return { version: 1, source, sourceRef, target };
  }
  return { version: 1, source, sourceRef };
}

export function formatLinkUri(link: PassageLink): string {
  if (link.version !== 1) {
    throw new Error(`Unsupported link version: ${String(link.version)}`);
  }
  const validated = validateLink(link.source, link.sourceRef, link.target);
  const base = `linkaverse:v1/${encodeRfc3986(validated.source)}/${encodeRfc3986(validated.sourceRef)}`;
  if (validated.target !== undefined) {
    return `${base}?target=${encodeRfc3986(validated.target)}`;
  }
  return base;
}

export function parseLinkUri(uri: string): PassageLink {
  if (typeof uri !== "string" || uri.length === 0) {
    throw new Error("URI must be a non-empty string");
  }
  if (uri.includes("#")) {
    throw new Error("Fragment identifiers are not allowed in linkaverse v1 URIs");
  }
  const colonIdx = uri.indexOf(":");
  if (colonIdx <= 0) {
    throw new Error("Missing URI scheme");
  }
  const scheme = uri.slice(0, colonIdx);
  if (scheme.toLowerCase() !== "linkaverse") {
    throw new Error(`Unsupported URI scheme: ${JSON.stringify(scheme)}`);
  }
  const rest = uri.slice(colonIdx + 1);
  if (rest.startsWith("//")) {
    throw new Error("Authority component is not allowed in linkaverse v1 URIs");
  }

  const qIdx = rest.indexOf("?");
  const pathPart = qIdx >= 0 ? rest.slice(0, qIdx) : rest;
  const queryPart = qIdx >= 0 ? rest.slice(qIdx + 1) : undefined;

  const segments = pathPart.split("/");
  if (segments.length !== 3) {
    throw new Error("Expected linkaverse:v1/<source>/<sourceRef>");
  }
  const [verSeg, rawSource, rawRef] = segments;
  if (verSeg !== "v1") {
    throw new Error(`Unsupported link version segment: ${JSON.stringify(verSeg)}`);
  }

  const source = decodeComponent(rawSource, "source");
  const sourceRef = decodeComponent(rawRef, "sourceRef");

  let target: string | undefined;
  if (queryPart !== undefined) {
    if (queryPart.length === 0) {
      throw new Error("Empty query string is not allowed");
    }
    const seen = new Set<string>();
    for (const pair of queryPart.split("&")) {
      const eqIdx = pair.indexOf("=");
      if (eqIdx < 0) {
        throw new Error(`Malformed query parameter: ${JSON.stringify(pair)}`);
      }
      const key = decodeComponent(pair.slice(0, eqIdx), "query key");
      if (key !== "target") {
        throw new Error(`Unknown query parameter: ${JSON.stringify(key)}`);
      }
      if (seen.has(key)) {
        throw new Error("Repeated query parameter: 'target'");
      }
      seen.add(key);
      const val = decodeComponent(pair.slice(eqIdx + 1), "target");
      if (val.length === 0) {
        throw new Error("Target query parameter must not be empty");
      }
      target = val;
    }
  }

  return validateLink(source, sourceRef, target);
}

export function parseLinkObject(data: unknown): PassageLink {
  if (typeof data !== "object" || data === null || Array.isArray(data)) {
    throw new Error("Link payload must be a JSON object");
  }
  const obj = data as Record<string, unknown>;
  const allowed = new Set(["version", "source", "sourceRef", "target"]);
  for (const key of Object.keys(obj)) {
    if (!allowed.has(key)) {
      throw new Error(`Unknown link field: ${JSON.stringify(key)}`);
    }
  }
  if (obj.version !== 1) {
    throw new Error(`Unsupported version: ${JSON.stringify(obj.version)}`);
  }
  if (typeof obj.source !== "string" || typeof obj.sourceRef !== "string") {
    throw new Error("Fields 'source' and 'sourceRef' are required strings");
  }
  if ("target" in obj) {
    if (typeof obj.target !== "string" || obj.target.length === 0) {
      throw new Error("Target must be omitted rather than null or empty");
    }
    return validateLink(obj.source, obj.sourceRef, obj.target);
  }
  return validateLink(obj.source, obj.sourceRef);
}
