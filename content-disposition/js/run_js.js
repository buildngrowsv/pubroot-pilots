const fs = require("fs");
const path = require("path");
const cd1 = require("content-disposition");
const cd2 = require("content-disposition-header");
const cd3 = require("content-disposition-parser");

const cases = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
const outDir = process.argv[3];
fs.mkdirSync(outDir, { recursive: true });

function run1(h) {
  try {
    const r = cd1.parse(h);
    const fn = Object.prototype.hasOwnProperty.call(r.parameters, "filename") ? r.parameters.filename : null;
    return { ok: true, disp: (r.type || "").toLowerCase(), filename: fn };
  } catch (e) {
    return { ok: false, disp: "", filename: null, error: String(e.message || e).slice(0, 120) };
  }
}

function run2(h) {
  try {
    const r = cd2.parse(h);
    const fn = Object.prototype.hasOwnProperty.call(r.parameters, "filename") ? r.parameters.filename : null;
    return { ok: true, disp: (r.type || "").toLowerCase(), filename: fn };
  } catch (e) {
    return { ok: false, disp: "", filename: null, error: String(e.message || e).slice(0, 120) };
  }
}

function run3(h) {
  try {
    const r = cd3(h);
    if (!r || (!r.type && r.filename === undefined)) {
      return { ok: false, disp: "", filename: null, error: "empty" };
    }
    const fn = r.filename !== undefined ? r.filename : null;
    return { ok: true, disp: (r.type || "").toLowerCase(), filename: fn };
  } catch (e) {
    return { ok: false, disp: "", filename: null, error: String(e.message || e).slice(0, 120) };
  }
}

for (const [name, fn] of [["js_cd", run1], ["js_cdh", run2], ["js_cdp", run3]]) {
  const res = {};
  for (const c of cases) res[c.id] = fn(c.header);
  const sorted = Object.fromEntries(Object.keys(res).sort().map(k => [k, res[k]]));
  fs.writeFileSync(path.join(outDir, name + ".json"), JSON.stringify(sorted, null, 2));
  console.log(name + ": " + cases.length + " cases");
}
