// JS adapter. Usage: node one.mjs file. shebang-command(string) on the file read as UTF-8 (cross-spawn passes the
// first bytes of the file the same way). Prints {status, cmd}: the returned string split once at the first space.
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
const shebangCommand = createRequire(import.meta.url)('shebang-command');
let r;
try {
  const s = shebangCommand(readFileSync(process.argv[2], 'utf8'));
  if (s == null || s === '') r = { status: 'ok', cmd: [] };
  else { const i = s.indexOf(' '); r = { status: 'ok', cmd: i < 0 ? [s] : [s.slice(0, i), s.slice(i + 1)] }; }
} catch (e) { r = { status: 'ERR: ' + String(e && e.message || e).slice(0, 200), cmd: [] }; }
process.stdout.write(JSON.stringify(r) + '\n');
