const fs = require("fs");
const path = require("path");
const SrtParser2 = require("srt-parser-2").default;
const subsrt = require("subsrt");

const caseDir = process.argv[2];
const outDir = process.argv[3];
fs.mkdirSync(outDir, { recursive: true });
const files = fs.readdirSync(caseDir).filter(f => f.endsWith(".srt")).sort();

function normT(t) {
  return String(t || "").replace(/\r\n/g, "\n").replace(/\r/g, "\n").replace(/\n+$/, "");
}

function runSrtP2(p) {
  try {
    const s = fs.readFileSync(p, "utf8");
    const parser = new SrtParser2();
    const items = parser.fromSrt(s);
    const cues = items.map(it => ({
      start: Math.round(it.startSeconds * 1000),
      end: Math.round(it.endSeconds * 1000),
      text: normT(it.text),
    }));
    return { ok: true, cues };
  } catch (e) {
    return { ok: false, error: String(e.message || e).slice(0, 100), cues: [] };
  }
}

function runSubsrt(p) {
  try {
    const s = fs.readFileSync(p, "utf8");
    const items = subsrt.parse(s, { format: "srt" }) || [];
    const cues = items.filter(it => it.type === "caption").map(it => ({
      start: Math.round(Number(it.start) || 0),
      end: Math.round(Number(it.end) || 0),
      text: normT(it.content !== undefined ? it.content : it.text),
    }));
    return { ok: true, cues };
  } catch (e) {
    return { ok: false, error: String(e.message || e).slice(0, 100), cues: [] };
  }
}

for (const [name, fn] of [["js_srtp2", runSrtP2], ["js_subsrt", runSubsrt]]) {
  const res = {};
  for (const f of files) res[f.slice(0, -4)] = fn(path.join(caseDir, f));
  fs.writeFileSync(path.join(outDir, name + ".json"), JSON.stringify(res, null, 2));
  console.log(name + ": " + files.length + " cases");
}
