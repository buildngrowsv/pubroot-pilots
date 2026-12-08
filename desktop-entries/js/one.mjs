// JS adapter. Usage: node one.mjs FILE -> {status, values}.
// desktop-entry-parser 1.0.0 (npm): parseDesktopFile(FILE) with its defaults; getMetadata(false) (no locale) for
// type, name, genericName, comment, icon, exec, terminal, noDisplay, hidden, categories, mimeType; getName(locale)
// for the localized Name.
import { createRequire } from "node:module";
const require = createRequire(import.meta.url);
const { parseDesktopFile } = require("desktop-entry-parser");
const path = process.argv[2];
let out;
try {
  const e = parseDesktopFile(path); const m = e.getMetadata(false);
  out = { status: "ok", values: { Type: m.type ?? null, Name: m.name ?? null, GenericName: m.genericName ?? null, Comment: m.comment ?? null,
    Icon: m.icon ?? null, Exec: m.exec ?? null, Terminal: m.terminal ?? null, NoDisplay: m.noDisplay ?? null, Hidden: m.hidden ?? null,
    Categories: m.categories ?? null, MimeType: m.mimeType ?? null,
    "Name@de_DE": e.getName("de_DE") ?? null, "Name@sr_RS@latin": e.getName("sr_RS@latin") ?? null } };
} catch (err) { out = { status: ("ERR: " + String(err)).split(path).join("<file>").slice(0, 200), values: {} }; }
console.log(JSON.stringify(out));
