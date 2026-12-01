// Persistent independent clients for the Python invariant driver's batched JSONL protocol.
import fs from "node:fs";
import readline from "node:readline";
import { LinkaverseEngine } from "../packages/ts/src/index.ts";
import { LinkaverseBundleEngine } from "../web/engine.js";

const clients = {
  typescript: LinkaverseEngine.fromDirectories(),
  browser: new LinkaverseBundleEngine(JSON.parse(fs.readFileSync(new URL("../web/bundle.json", import.meta.url)))),
};
for await (const line of readline.createInterface({ input: process.stdin })) {
  const failures = [];
  for (const [src, dst, ref, expected] of JSON.parse(line)) {
    for (const [client, engine] of Object.entries(clients)) {
      try {
        const r = engine.resolve(ref, src, dst);
        const fb = r.fallback;
        const actual = [r.status, r.targets, fb ? [fb.ref, fb.kind, !!fb.inFootnote] : null,
          r.hops.map(h => [h.from, h.to, h.ref])];
        if (JSON.stringify(actual) !== JSON.stringify(expected)) {
          failures.push({ src, dst, ref, check: client + "-parity", actual, expected });
        }
      } catch (error) {
        failures.push({ src, dst, ref, check: client + "-exception", error: String(error) });
      }
    }
  }
  console.log(JSON.stringify(failures));
}
