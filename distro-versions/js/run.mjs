// Node adapter. Usage: node run.mjs cases.json out.json. deb-version-compare(a, b) returns -1, 0 or 1.
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const compare = require("deb-version-compare");
const cases = JSON.parse(readFileSync(process.argv[2], "utf8"));
const out = { "deb-version-compare": {} };
for (const c of cases) {
  if (c.fam !== "deb") continue;
  let r;
  try { const v = compare(c.a, c.b); r = v < 0 ? "<" : v > 0 ? ">" : v === 0 ? "=" : `ODD: ${v}`; }
  catch (e) { r = `ERR: ${String(e.message).slice(0, 120)}`; }
  out["deb-version-compare"][c.id] = r;
}
writeFileSync(process.argv[3], JSON.stringify(out, null, 1));
