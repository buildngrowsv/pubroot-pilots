// ar-async adapter. Usage: node adapt.js listfile out.json
const fs = require("fs"), crypto = require("crypto");
const { ArReader } = require("ar-async");
function one(p) {
  return new Promise((resolve) => {
    const entries = [];
    let done = false;
    const fin = (r) => { if (!done) { done = true; resolve(r); } };
    let reader;
    try { reader = new ArReader(p); } catch (e) { return fin({ status: "error", error: String(e).slice(0, 200), entries: [] }); }
    reader.on("error", (e) => fin({ status: "error", error: String(e && e.message || e).slice(0, 200), entries: [] }));
    reader.on("entry", (entry, next) => {
      let name;
      try { name = entry.fileName(); } catch (e) { return fin({ status: "error", error: String(e).slice(0, 200), entries: [] }); }
      const chunks = [];
      let s;
      try { s = entry.fileData(); } catch (e) { return fin({ status: "error", error: String(e).slice(0, 200), entries: [] }); }
      s.on("data", (c) => chunks.push(c));
      s.on("error", (e) => fin({ status: "error", error: String(e).slice(0, 200), entries: [] }));
      s.on("end", () => {
        const buf = Buffer.concat(chunks);
        const nb = Buffer.isBuffer(name) ? name : Buffer.from(String(name), "utf8");
        entries.push({ name: nb.toString("hex"), size: buf.length, mode: entry.mode(), uid: entry.uid(), gid: entry.gid(), sha256: crypto.createHash("sha256").update(buf).digest("hex") });
        next();
      });
    });
    reader.on("end", () => fin({ status: "ok", entries }));
    reader.on("close", () => fin({ status: "ok", entries }));
  });
}
(async () => {
  const res = {};
  for (const p of fs.readFileSync(process.argv[2], "utf8").split("\n").map((l) => l.trim()).filter(Boolean)) {
    let t; res[p] = await Promise.race([one(p), new Promise((r) => { t = setTimeout(() => r({ status: "crash", error: "timeout", entries: [] }), 10000); })]); clearTimeout(t);
  }
  fs.writeFileSync(process.argv[3], JSON.stringify(res, null, 1));
})();
