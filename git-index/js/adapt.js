// isomorphic-git adapter. Usage: node adapt.js <listfile> <outfile>
// Each index file is copied to <tmp>/<n>/.git/index and read through the public API:
// git.walk with git.STAGE(), which yields one entry per path (see paper).
const fs = require('fs'); const path = require('path'); const os = require('os');
const git = require('isomorphic-git');
const [lst, outp] = process.argv.slice(2);
(async () => {
  const res = {};
  const files = fs.readFileSync(lst, 'utf8').split('\n').filter(l => l.trim());
  let n = 0;
  for (const f of files) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'iso-'));
    fs.mkdirSync(path.join(dir, '.git'));
    fs.copyFileSync(f, path.join(dir, '.git', 'index'));
    try {
      const rows = await git.walk({ fs, dir, trees: [git.STAGE()], map: async (fp, ents) => {
        const e = ents[0]; if (!e || fp === '.') return;
        const type = await e.type(); if (type === 'tree') return;
        return [fp, await e.mode(), await e.oid()];
      }});
      const entries = rows.filter(r => r).map(([fp, mode, oid]) => ({ path: Buffer.from(fp, 'utf8').toString('hex'), mode: mode.toString(8).padStart(6, '0'), oid, stage: null, skip: null, ita: null }));
      res[f] = { status: 'ok', entries };
    } catch (e) {
      res[f] = { status: 'error', error: String(e.code || '') + ': ' + String(e.message).split('\n').pop().slice(0, 160), entries: [] };
    }
    fs.rmSync(dir, { recursive: true, force: true });
  }
  fs.writeFileSync(outp, JSON.stringify(res));
})();
