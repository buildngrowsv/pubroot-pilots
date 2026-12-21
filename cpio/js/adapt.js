// JS adapters. Usage: node adapt.js <cpio-stream|node-cpio> <listfile> <outfile>
const fs = require('fs'), crypto = require('crypto'), path = require('path');
const [lib, lst, outp] = process.argv.slice(2);
const files = fs.readFileSync(lst, 'utf8').split('\n').map(s => s.trim()).filter(Boolean);
const hex = b => Buffer.from(b).toString('hex');
const sha = b => crypto.createHash('sha256').update(b).digest('hex');

function cpioStream(f) {
  return new Promise((resolve) => {
    const extract = require('cpio-stream').extract();
    const ents = []; let failed = null; let pending = 0; let ended = false;
    const done = () => { if (ended && pending === 0) resolve(failed && ents.length === 0 ? {status:'error', error: failed, entries: []} : failed ? {status:'error', error: failed, entries: ents} : {status:'ok', entries: ents}); };
    extract.on('entry', (h, stream, next) => {
      const chunks = []; pending++;
      stream.on('data', c => chunks.push(c));
      stream.on('end', () => {
        const data = h.linkname !== undefined ? Buffer.from(h.linkname, 'utf8') : Buffer.concat(chunks);
        const mode = h.mode;
        const t = mode & 0o170000;
        ents.push({name: hex(Buffer.from(h.name, 'latin1')), mode, size: h.size, uid: h.uid, gid: h.gid, nlink: h.nlink === undefined ? null : h.nlink,
                   sha256: t === 0o100000 ? sha(data) : null, link: t === 0o120000 ? hex(data) : null});
        pending--; next(); done();
      });
      stream.on('error', e => { failed = String(e.message); pending--; done(); });
      stream.resume();
    });
    extract.on('error', e => { failed = String(e.message); ended = true; done(); });
    extract.on('finish', () => { ended = true; done(); });
    extract.on('close', () => { ended = true; done(); });
    extract.end(fs.readFileSync(f));
  });
}

function modeOf(m) {
  const types = {regular: 0o100000, directory: 0o040000, symbolic: 0o120000, symlink: 0o120000, fifo: 0o010000, character: 0o020000, block: 0o060000, socket: 0o140000};
  let mode = types[m.type] || 0;
  const p = m.permission;
  mode |= (p.user.read ? 256 : 0) | (p.user.write ? 128 : 0) | (p.user.executable ? 64 : 0);
  mode |= (p.group.read ? 32 : 0) | (p.group.write ? 16 : 0) | (p.group.executable ? 8 : 0);
  mode |= (p.world.read ? 4 : 0) | (p.world.write ? 2 : 0) | (p.world.executable ? 1 : 0);
  mode |= (m.suid ? 0o4000 : 0) | (m.sgid ? 0o2000 : 0) | (m.sticky ? 0o1000 : 0);
  return mode;
}
function nodeCpio(f) {
  const c = require('cpio');
  const buf = fs.readFileSync(f);
  let fmt = 'newc';
  const magic = buf.toString('latin1', 0, 6);
  if (magic === '070707') fmt = 'odc';
  else if (buf.length >= 2 && ((buf[0] === 0xc7 && buf[1] === 0x71) || (buf[0] === 0x71 && buf[1] === 0xc7))) fmt = 'pwb';
  const ents = [];
  for (const e of c.parseCPIO(buf, 512, fmt)) {
    const mode = modeOf(e.mode); const t = mode & 0o170000;
    const name = Buffer.from(e.name, 'utf8');
    const content = e.content ? Buffer.from(e.content) : Buffer.alloc(0);
    ents.push({name: hex(name), mode, size: typeof e.size === 'bigint' ? Number(e.size) : e.size, uid: Number(e.ownerUID), gid: Number(e.ownerGID), nlink: null,
               sha256: t === 0o100000 ? sha(content) : null, link: t === 0o120000 ? hex(content) : null});
  }
  return {status: 'ok', entries: ents};
}
(async () => {
  const out = {};
  for (const f of files) {
    try { out[f] = lib === 'cpio-stream' ? await cpioStream(f) : nodeCpio(f); }
    catch (e) { out[f] = {status: 'error', error: String(e && e.message || e).slice(0, 200), entries: []}; }
  }
  fs.writeFileSync(outp, JSON.stringify(out));
})();
