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
    fallback?: { ref: string; inFootnote?: boolean };
  };
}

interface ConformanceSuite {
  name: string;
  cases: ConformanceCase[];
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
      if (vec.expected.fallback) {
        assert.ok(res.fallback, `[${file}::${vec.id}] expected fallback anchor`);
        assert.equal(res.fallback.ref, vec.expected.fallback.ref);
        if (vec.expected.fallback.inFootnote !== undefined) {
          assert.equal(res.fallback.inFootnote, vec.expected.fallback.inFootnote);
        }
      }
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
  assert.ok(ids.includes("yvp-111-niv11"));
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

test("packed browser bundle + web/engine.js passes all 122 v1 conformance vectors", () => {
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
      if (vec.expected.fallback) {
        assert.ok(res.fallback, `[web::${file}::${vec.id}] expected fallback`);
        assert.equal(res.fallback.ref, vec.expected.fallback.ref);
      }
    }
  }
  assert.ok(total >= 120, `Expected at least 120 vectors in web bundle check, ran ${total}`);
});
