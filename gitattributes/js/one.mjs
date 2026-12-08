// JS adapter. Usage: node one.mjs REPO < {"paths": [...]} -> {status, results}.
// git-attributes 1.0.1 (npm): one GitAttributes object; parse() the top-level .gitattributes, then .git/info/attributes
// (parse() appends rules, and attrsForPath lets later rules override earlier ones). The package has no notion of
// subdirectory attribute files, so those are not loaded. Values: true -> set, false -> unset, string -> value.
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const GitAttributes = require("git-attributes");
const repo = process.argv[2];
const q = JSON.parse(fs.readFileSync(0, "utf8"));
const out = { status: "ok", results: {} };
try {
  const ga = new GitAttributes();
  for (const f of [".gitattributes", ".git/info/attributes"]) {
    const p = path.join(repo, f);
    if (fs.existsSync(p)) ga.parse(fs.readFileSync(p, "utf8"));
  }
  for (const p of q.paths) {
    try {
      const a = ga.attrsForPath(p), d = {};
      for (const [k, v] of Object.entries(a)) {
        if (v === true) d[k] = "set"; else if (v === false) d[k] = "unset";
        else if (v === null || v === undefined) continue; else d[k] = "value:" + String(v);
      }
      out.results[p] = d;
    } catch (e) { out.results[p] = { __error__: String(e).slice(0, 160) }; }
  }
} catch (e) { out.status = "ERR: " + String(e).slice(0, 200); }
console.log(JSON.stringify(out));
