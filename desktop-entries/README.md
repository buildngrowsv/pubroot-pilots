# Desktop entry parsers vs GLib

Differential test of five third-party `.desktop` file parsers against GLib's `GKeyFile` (GLib 2.84.4, the Debian
trixie build `libglib2.0-0t64` 2.84.4-3~deb13u5, downloaded and sha256-checked by `tools/get_glib.sh` and loaded
with ctypes), the parser behind `GDesktopAppInfo`.

| library | version | entry point |
|---|---|---|
| pyxdg | 0.28 | `xdg.DesktopEntry.DesktopEntry(path)`, `get()`; locale via `xdg.Locale.update()` |
| desktop-entry-lib | 5.0 | `DesktopEntry.from_file(path)`; locale via `get_translated_text()` (adapter stubs `locale.getlocale`) |
| freedesktop-desktop-entry (Rust) | 0.8.4 | `DesktopEntry::from_path(path, None)`, `desktop_entry()`, `name(&[locale])` |
| codeberg.org/tslocum/desktop (Go) | v0.1.6 | `desktop.Parse(reader, buf)` (no list, NoDisplay/Hidden or locale API) |
| desktop-entry-parser (npm) | 1.0.0 | `parseDesktopFile(path)`, `getMetadata(false)`, `getName(locale)` |

Queries, all in `[Desktop Entry]`: Type, Name, GenericName, Comment, Icon, Exec (strings, escapes decoded); Terminal,
NoDisplay, Hidden (booleans); Categories, MimeType (string lists); Name localized for `de_DE` and `sr_RS@latin`.
GLib side: `g_key_file_load_from_data` with `G_KEY_FILE_KEEP_TRANSLATIONS`; a file is rejected if loading fails or the
first group is not `[Desktop Entry]`; a key that is missing or whose value GLib refuses is null. Equivalences
applied before comparing (so API style is not scored): missing string = "", missing or unreadable boolean = false,
missing list = []. Classes: **A** agree, **W** a query differs, **R** library fails where GLib loads, **L** library
loads where GLib rejects, **B** both reject.

One case (T090) is where GLib itself departs from the Desktop Entry Specification's locale order; the report lists
both values.

## Inputs

* `gen_cases.py` -> `cases.json`: 99 hand-written files in groups S structure, V values, E escapes, X Exec strings,
  B booleans, L lists, T localized keys.
* `realworld/sources.tsv`: 365 `.desktop` files from 299 Debian trixie `main` architecture-`all` packages (the 300
  packages with the lowest sha1(name) among the 424 whose .deb is at most 3 MB and that install
  `usr/share/applications/*.desktop`; one package ships only symlinks). Listed: package, version, .deb path and
  sha256, file path and sha256. `realworld/fetch_sources.sh` downloads the .debs from deb.debian.org and extracts the
  files into git-ignored `results/.rw/`. The real-world report keeps classes and query names only (`--no-values`);
  `realworld/why.py` counts file features (spacing, locale keys, NoDisplay) without quoting values.

## Run

    DE_PY=/path/to/python-with-pyxdg-and-desktop-entry-lib CARGO=cargo ./run_all.sh

Outputs in `results/`: `cases.report.txt`, `cases.summary.json`, `realworld.report.txt`, `realworld.summary.json`,
`realworld.why.txt`, `versions.txt`. Two runs in this tree and one from a clean `git archive` export gave
byte-identical results.
