import { execFileSync } from "node:child_process";
import { tmpdir } from "node:os";
import { gzipSync } from "node:zlib";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { LinkaverseBundleEngine } from "../../../web/engine.js";
import {
  LinkaverseEngine,
  formatLinkUri,
  parseLinkObject,
  parseLinkUri,
  parseSpan,
} from "../src/index.ts";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..", "..");
const engine = LinkaverseEngine.fromDirectories();

interface ConformanceCase {
  id: string;
  source: string;
  sourceRef: string;
  target: string;
  expected: {
    status: string;
    targets: string[];
    fallbackRef?: string | null;
    fallback?: { ref: string; inFootnote?: boolean };
  };
}

interface ConformanceSuite {
  name: string;
  cases: ConformanceCase[];
}

function checkFallback(vec: ConformanceCase, actual?: { ref: string; inFootnote?: boolean } | null) {
  const { fallback, fallbackRef } = vec.expected;
  if (fallbackRef !== undefined) {
    assert.equal(actual?.ref ?? null, fallbackRef, `${vec.id}: fallbackRef`);
  }
  if (fallback) {
    assert.equal(actual?.ref, fallback.ref, `${vec.id}: fallback.ref`);
    if (fallback.inFootnote !== undefined) {
      assert.equal(actual?.inFootnote, fallback.inFootnote, `${vec.id}: fallback.inFootnote`);
    }
  }
}

test("all v1 conformance vectors pass in TypeScript runtime", () => {
  const suiteDir = path.join(repoRoot, "conformance", "v1");
  const files = fs.readdirSync(suiteDir).filter((f) => f.endsWith(".json")).sort();
  assert.ok(files.length > 0, "Expected at least one conformance suite file");

  let total = 0;
  for (const file of files) {
    const suite = JSON.parse(
      fs.readFileSync(path.join(suiteDir, file), "utf-8"),
    ) as ConformanceSuite;
    for (const vec of suite.cases) {
      total += 1;
      const res = engine.resolve(vec.sourceRef, vec.source, vec.target);
      assert.equal(
        res.status,
        vec.expected.status,
        `[${file}::${vec.id}] status mismatch: expected ${vec.expected.status}, got ${res.status}`,
      );
      assert.deepEqual(
        res.targets,
        vec.expected.targets,
        `[${file}::${vec.id}] targets mismatch`,
      );
      checkFallback(vec, res.fallback);
    }
  }
  assert.ok(total >= 80, `Expected at least 80 conformance vectors, ran ${total}`);
});

test("identity resolution and reversed range validation", () => {
  const res = engine.resolve("JHN 3:16", "eng", "eng");
  assert.equal(res.status, "exact");
  assert.deepEqual(res.targets, ["JHN 3:16"]);

  assert.throws(() => parseSpan("JHN 3:16-14"), /Reversed/);
  assert.throws(() => parseSpan("not-a-ref"), /Invalid/);
});

test("engine loads compiled schemes and all extracted YVP profiles", () => {
  const ids = engine.availableIds();
  assert.ok(ids.includes("eng"));
  assert.ok(ids.includes("org"));
  assert.ok(ids.includes("yvp-1-kjv"));
  assert.ok(ids.includes("yvp-59-esv"));
  assert.ok(ids.includes("yvp-111-niv11"));
  assert.ok(ids.includes("yvp-114-nkjv"));
  assert.ok(ids.includes("yvp-116-nlt"));
  assert.ok(ids.includes("yvp-149-rvr1960"));
  assert.ok(ids.includes("yvp-93-lsg"));
  assert.ok(ids.includes("yvp-823-vulg"));
});

test("linkaverse v1 URI and JSON request codec matches spec/link-format.md", () => {
  const uri = "linkaverse:v1/kjv-1769/MAT%2018%3A11?target=niv-2011";
  const link = parseLinkUri(uri);
  assert.deepEqual(link, {
    version: 1,
    source: "kjv-1769",
    sourceRef: "MAT 18:11",
    target: "niv-2011",
  });
  assert.equal(formatLinkUri(link), uri);
  assert.deepEqual(parseLinkObject(link), link);

  const noTarget = parseLinkUri("LINKAVERSE:v1/org/PSA%2051%3A0");
  assert.equal(noTarget.target, undefined);
  assert.equal(formatLinkUri(noTarget), "linkaverse:v1/org/PSA%2051%3A0");

  for (const bad of [
    "linkaverse://v1/eng/JHN%203%3A16",
    "linkaverse:v2/eng/JHN%203%3A16",
    "linkaverse:v1/eng/JHN%203%3A16#frag",
    "linkaverse:v1/eng/JHN%203%3A16?target=",
    "linkaverse:v1/eng/JHN%203%3A16?target=org&target=lxx",
    "linkaverse:v1/eng/JHN%203%3A16?extra=1",
    "linkaverse:v1/ENG/JHN%203%3A16",
  ]) {
    assert.throws(() => parseLinkUri(bad), `Expected rejection for ${bad}`);
  }
  assert.throws(() => parseLinkObject({ version: 1, source: "eng", sourceRef: "JHN 3:16", target: null }));
});

test("packed browser bundle + web/engine.js passes all v1 conformance vectors", () => {
  const bundle = JSON.parse(fs.readFileSync(path.join(repoRoot, "web", "bundle.json"), "utf-8"));
  const webEngine = new LinkaverseBundleEngine(bundle);
  const suiteDir = path.join(repoRoot, "conformance", "v1");
  const files = fs.readdirSync(suiteDir).filter((f) => f.endsWith(".json")).sort();
  let total = 0;
  for (const file of files) {
    const suite = JSON.parse(fs.readFileSync(path.join(suiteDir, file), "utf-8")) as ConformanceSuite;
    for (const vec of suite.cases) {
      total += 1;
      const res = webEngine.resolve(vec.sourceRef, vec.source, vec.target);
      assert.equal(res.status, vec.expected.status, `[web::${file}::${vec.id}] status mismatch`);
      assert.deepEqual(res.targets, vec.expected.targets, `[web::${file}::${vec.id}] targets mismatch`);
      checkFallback(vec, res.fallback);
    }
  }
  assert.ok(total >= 120, `Expected at least 120 vectors in web bundle check, ran ${total}`);
});

test("compact data retains all resolver inputs and matches both engines across the suite", t => {
  const temp = fs.mkdtempSync(path.join(tmpdir(), "linkaverse-compact-"));
  t.after(() => fs.rmSync(temp, { recursive: true, force: true }));
  const output = execFileSync("python3", [
    path.join(repoRoot, "tools/build_bundle.py"), "--compact", "--out", path.join(temp, "compact.json"),
  ], { encoding: "utf-8" });
  assert.match(output, /Wrote/);
  const bytes = fs.readFileSync(path.join(temp, "compact.json"));
  assert.ok(gzipSync(bytes, { level: 9 }).length < 80 * 1024);
  const wire = JSON.parse(bytes.toString());
  const web = new LinkaverseBundleEngine(wire);
  const sdk = LinkaverseEngine.fromBundle(wire);
  const full = JSON.parse(fs.readFileSync(path.join(repoRoot, "web/bundle.json"), "utf-8"));
  // Remove only the metadata the compact format explicitly excludes.
  for (const scheme of Object.values(full.schemes) as any[]) {
    for (const rule of scheme.mappings) delete rule.n;
    for (const u of scheme.um ?? []) delete u.n;
  }
  for (const profile of Object.values(full.profiles) as any[]) {
    delete profile.name;
    delete profile.fp;
    for (const rule of profile.mo ?? []) delete rule.n;
    for (const omission of profile.om ?? []) delete omission.note;
    for (const u of profile.um ?? []) delete u.n;
  }
  assert.deepEqual(web.bundle, full);
  assert.deepEqual(sdk.availableIds(), engine.availableIds());
  const suites = path.join(repoRoot, "conformance/v1");
  for (const filename of fs.readdirSync(suites).filter(name => name.endsWith(".json"))) {
    const suite = JSON.parse(fs.readFileSync(path.join(suites, filename), "utf8")) as ConformanceSuite;
    for (const v of suite.cases) {
      const args = [v.sourceRef, v.source, v.target] as const;
      const { note: _expectedNote, ...expected } = engine.resolve(...args);
      for (const runtime of [sdk, web]) {
        const { note: _note, ...actual } = runtime.resolve(...args);
        assert.deepEqual(JSON.parse(JSON.stringify(actual)), JSON.parse(JSON.stringify(expected)), v.id);
      }
    }
  }

  // Numeric YouVersion ID lookup parity across directory SDK, compact v2 SDK, and compact v2 browser runtime
  const fullWeb = new LinkaverseBundleEngine(JSON.parse(fs.readFileSync(path.join(repoRoot, "web/bundle.json"), "utf-8")));
  const fullSdk = LinkaverseEngine.fromBundle(JSON.parse(fs.readFileSync(path.join(repoRoot, "web/bundle.json"), "utf-8")));
  const probes = JSON.parse(execFileSync("python3", [path.join(repoRoot, "tools/sdk_probes.py")], {
    encoding: "utf-8", maxBuffer: 64 * 1024 * 1024,
  }));
  assert.ok(probes.cases.length);
  for (const [name, runtime] of Object.entries({ engine, sdk, web, fullWeb, fullSdk })) {
    for (const [id, profile] of Object.entries(probes.aliases)) {
      assert.equal(runtime.profileIdForYouVersion(Number(id)), profile, `${name}: Bible ${id}`);
    }
    for (const expected of probes.cases) {
      const { sourceRef, source, target } = expected;
      const { note: _note, ...actual } = runtime.resolve(sourceRef, source, target);
      assert.deepEqual({ ...actual, fallback: actual.fallback ?? null }, expected,
        `${name}: ${source} ${sourceRef} -> ${target}`);
    }
    assert.equal(runtime.profileIdForYouVersion(1), "yvp-1-kjv");
    assert.equal(runtime.profileIdForYouVersion(59), "yvp-59-esv");
    assert.equal(runtime.profileIdForYouVersion(111), "yvp-111-niv11");
    assert.equal(runtime.profileIdForYouVersion(114), "yvp-114-nkjv");
    assert.equal(runtime.profileIdForYouVersion(116), "yvp-116-nlt");
    assert.equal(runtime.profileIdForYouVersion(149), "yvp-149-rvr1960");
    assert.equal(runtime.profileIdForYouVersion(93), "yvp-93-lsg");
    assert.equal(runtime.profileIdForYouVersion(3034), "yvp-3034-bsb");
    assert.equal(runtime.profileIdForYouVersion(0), undefined);
    assert.equal(runtime.profileIdForYouVersion(-1), undefined);
    assert.equal(runtime.profileIdForYouVersion(999999), undefined);

    const rev = runtime.resolveYouVersion("REV 12:17", 59, 116);
    assert.equal(rev.source, "yvp-59-esv");
    assert.equal(rev.target, "yvp-116-nlt");
    assert.equal(rev.status, "split");
    assert.deepEqual(rev.targets, ["REV 12:17-18"]);

    const mat = runtime.resolveYouVersion("MAT 12:47", 116, 59);
    assert.equal(mat.status, "absent_textual_variant");
    assert.deepEqual(mat.targets, []);
    assert.equal(mat.fallback?.ref, "MAT 12:46-48");
    assert.equal(mat.fallback?.inFootnote, true);

    const num = runtime.resolveYouVersion("NUM 1:20", 59, 116);
    assert.equal(num.status, "merged");
    assert.deepEqual(num.targets, ["NUM 1:20-21"]);

    const psa47 = runtime.resolveYouVersion("PSA 47:10", 149, 1);
    assert.equal(psa47.source, "yvp-149-rvr1960");
    assert.equal(psa47.target, "yvp-1-kjv");
    assert.equal(psa47.status, "partial");
    assert.deepEqual(psa47.targets, ["PSA 47:9b"]);

    const jn3 = runtime.resolveYouVersion("3JN 1:15", 149, 114);
    assert.equal(jn3.status, "partial");
    assert.deepEqual(jn3.targets, ["3JN 1:14b"]);

    assert.throws(() => runtime.resolveYouVersion("JHN 3:16", 999999, 116));
    assert.throws(() => runtime.resolveYouVersion("JHN 3:16", 59, 0));
  }
});
