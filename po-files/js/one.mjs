// JS adapters. Usage: node one.mjs gettext-parser|pofile file.po
// Documented entry points, default options: gettextParser.po.parse(Buffer); PO.load(filename, cb).
import { readFileSync } from 'node:fs';
import gettextParser from 'gettext-parser';
import PO from 'pofile';
const [lib, path] = process.argv.slice(2);
const ent = (ctx, id, plural, str, fuzzy, obsolete) => ({ ctx: ctx ?? null, id, plural: plural ?? null, str: [...str], fuzzy: !!fuzzy, obsolete: !!obsolete });
const flags = f => (Array.isArray(f) ? f.join('\n') : (f || '')).split(/[,\s]+/).includes('fuzzy');
const done = r => { process.stdout.write(JSON.stringify(r) + '\n'); };
try {
  if (lib === 'gettext-parser') {
    const po = gettextParser.po.parse(readFileSync(path));
    const out = [];
    for (const [table, obs] of [[po.translations, false], [po.obsolete || {}, true]])
      for (const ctx of Object.keys(table)) for (const id of Object.keys(table[ctx])) {
        const e = table[ctx][id];
        out.push(ent(e.msgctxt, e.msgid, e.msgid_plural, e.msgstr || [], flags(e.comments && e.comments.flag), obs));
      }
    done({ status: 'ok', entries: out });
  } else {
    PO.load(path, (err, po) => {
      if (err) return done({ status: 'ERR: ' + String(err.message || err).slice(0, 200), entries: [] });
      done({ status: 'ok', entries: po.items.map(i => ent(i.msgctxt, i.msgid, i.msgid_plural, i.msgstr, i.flags && i.flags.fuzzy, i.obsolete)) });
    });
  }
} catch (e) { done({ status: 'ERR: ' + String(e && e.message || e).slice(0, 200), entries: [] }); }
