import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { LinkaverseEngine, parseSpan } from "../src/index.ts";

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
