// Node adapter, one lookup per call. Usage: node one.mjs CONFIG HOST -> JSON {status, values}.
// ssh-config 5.3.1 (cyjake): SSHConfig.parse(text).compute(host); keys lower-cased.
import { readFileSync } from "node:fs";
import SSHConfig from "ssh-config";
const KEYS = ["hostname", "user", "port", "identityfile", "proxyjump", "proxycommand", "forwardagent", "compression",
  "identitiesonly", "stricthostkeychecking", "serveraliveinterval", "serveralivecountmax", "connecttimeout", "sendenv", "localforward"];
let out;
try {
  const r = SSHConfig.parse(readFileSync(process.argv[2], "utf8")).compute(process.argv[3]);
  const low = {}; for (const [k, v] of Object.entries(r)) low[k.toLowerCase()] = v;
  const values = {};
  for (const k of KEYS) { const v = low[k]; values[k] = v === undefined ? null : Array.isArray(v) ? v.map(String) : String(v); }
  out = { status: "ok", values };
} catch (e) { out = { status: `ERR: ${String(e.message).slice(0, 150)}`, values: {} }; }
console.log(JSON.stringify(out));
