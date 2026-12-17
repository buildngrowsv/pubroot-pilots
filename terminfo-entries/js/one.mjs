// Adapter for blessed 0.1.81 Tput.parseTerminfo (extended section on). Usage: node one.mjs <path> <caps.json>
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const Tput = require("blessed/lib/tput.js");
const [path, capsPath] = process.argv.slice(2);
const caps = JSON.parse(fs.readFileSync(capsPath, "utf8"));
const l2s = {}; for (const k of ["bool", "num", "str"]) for (const [s, l] of caps[k]) l2s[l] = s;
const hex = (s) => Buffer.from(s, "latin1").toString("hex");
let out;
try {
  const t = Object.create(Tput.prototype); t.extended = true; t.debug = false;
  const info = t.parseTerminfo(fs.readFileSync(path), path);
  const names = info.names.slice(); if (info.desc !== undefined) names.push(info.desc); // blessed splits the last field off as info.desc
  const bools = [], nums = {}, strs = {};
  for (const [k, v] of Object.entries(info.bools || {})) if (v === true) bools.push(l2s[k] || k);
  for (const [k, v] of Object.entries(info.numbers || {})) nums[l2s[k] || k] = v;
  for (const [k, v] of Object.entries(info.strings || {})) if (typeof v === "string") strs[l2s[k] || k] = hex(v);
  bools.sort();
  out = { status: "ok", names, bools, nums, strs };
} catch (e) { out = { status: "reject: " + String(e && e.message || e).slice(0, 120) }; }
console.log(JSON.stringify(out));
