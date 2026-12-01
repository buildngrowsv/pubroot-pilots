// Node adapter. Usage: node run.mjs cases.json out.json. maven-artifact-version 0.0.1 (a TypeScript port of
// maven-artifact's versioning package): new ComparableVersion(a).compareTo(new ComparableVersion(b)).
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { ComparableVersion } = require("maven-artifact-version");
const cases = JSON.parse(readFileSync(process.argv[2], "utf8"));
const out = { "maven-artifact-version": {} };
for (const c of cases) {
  let r;
  try { const v = new ComparableVersion(c.a).compareTo(new ComparableVersion(c.b)); r = v < 0 ? "<" : v > 0 ? ">" : v === 0 ? "=" : `ODD: ${v}`; }
  catch (e) { r = `ERR: ${String(e.message).slice(0, 120)}`; }
  out["maven-artifact-version"][c.id] = r;
}
writeFileSync(process.argv[3], JSON.stringify(out, null, 1));
