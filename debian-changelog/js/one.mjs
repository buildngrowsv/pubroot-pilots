// JS adapter. Usage: node one.mjs FILE -> {status, entries}.
// deb-changelog 1.0.9 (npm): new ChangeLog(text); chunk() splits the file into stanzas, parse(stanza) returns
// pkgname, version + versionExtra (joined here: the package splits one version string into the two fields),
// series, priority, firstname + lastname + email (joined with spaces), timestamp.
import fs from "node:fs";
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const ChangeLog = require("deb-changelog");
const out = { status: "ok", entries: [] };
try {
  const cl = new ChangeLog(fs.readFileSync(process.argv[2], "utf8"));
  for (const s of await cl.chunk()) {
    const m = await cl.parse(s);
    out.entries.push({ source: m.pkgname ?? null, version: (m.version ?? "") + (m.versionExtra ?? ""), distribution: m.series ?? null,
      urgency: m.priority ?? null, maintainer: [m.firstname, m.lastname, m.email].filter(Boolean).join(" ") || null, date: m.timestamp ?? null });
  }
} catch (e) { out.status = "ERR: " + String(e).slice(0, 200); out.entries = []; }
console.log(JSON.stringify(out));
