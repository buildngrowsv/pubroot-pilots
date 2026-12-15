// JavaScript adapters. Usage: node one.mjs parse-diff|jsdiff file. Prints {status, files: [[old, new, added, deleted, binary]]}.
// The file is read as UTF-8 (invalid bytes become U+FFFD). parse-diff: parseDiff(text) -> from, to, additions, deletions.
// jsdiff (npm "diff"): parsePatch(text) -> oldFileName, newFileName, hunks[].lines counted by first character.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const require = createRequire(import.meta.url);
const [lib, path] = process.argv.slice(2);
const text = readFileSync(path, 'utf8');
let r;
try {
  let files = [];
  if (lib === 'parse-diff') {
    const parse = require('parse-diff');
    files = parse(text).map(f => [f.from ?? null, f.to ?? null, f.additions, f.deletions, false]);
  } else {
    const { parsePatch } = await import('diff');
    files = parsePatch(text).map(p => {
      let a = 0, d = 0;
      for (const h of p.hunks) for (const l of h.lines) { if (l[0] === '+') a++; else if (l[0] === '-') d++; }
      return [p.oldFileName ?? null, p.newFileName ?? null, a, d, false];
    });
  }
  r = { status: 'ok', files };
} catch (e) { r = { status: 'error', message: String(e && e.message || e).slice(0, 200), files: [] }; }
console.log(JSON.stringify(r));
