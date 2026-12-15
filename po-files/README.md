# PO file parsers vs GNU gettext

Differential test of seven third-party gettext PO parsers against GNU gettext's own reader, `libgettextpo`
(gettext 0.23.1, the Debian trixie packages `gettext` and `libgettextpo0` 0.23.1-2, downloaded and sha256-checked
by `tools/get_gettext.sh` and loaded with ctypes). `po_file_read_v3` is the PO reader of the gettext tools; the
`msgfmt` exit status (default options, output to /dev/null) is recorded alongside as a second, stricter GNU view.

| library | version | entry point (default options) |
|---|---|---|
| polib | 1.2.0 | `polib.pofile(path)` |
| Babel | 2.19.0 | `babel.messages.pofile.read_po(binary file)`, messages plus `catalog.obsolete` |
| gettext-parser (npm) | 10.0.4 | `gettextParser.po.parse(Buffer)`, `translations` plus `obsolete` |
| pofile (npm) | 1.1.4 | `PO.load(path, cb)`, `po.items` |
| github.com/leonelquinteros/gotext (Go) | v1.8.0 | `NewPo().ParseFile(path)`, `GetTranslations()`, `GetCtxTranslations()` |
| github.com/chai2010/gettext-go (Go) | v1.0.3 | `po.LoadFile(path)`, `Messages` |
| polib (Rust) | 0.3.0 | `polib::po_file::parse(path)`, `catalog.messages()` |

Compared: the multiset of entries (obsolete, msgctxt, msgid, msgid_plural, msgstr list, fuzzy flag), header entry
(msgid "" without context) left out. Strings are compared as decoded Unicode; libgettextpo's bytes are decoded with
the header charset (UTF-8 when the header has none or the `CHARSET` placeholder). Where a library has no model for a
feature, the reference is reduced the same way before comparing: gotext has no flags (fuzzy ignored), gotext,
gettext-go and polib (Rust) have no obsolete entries (dropped from the reference) and keep the context as a plain
string (empty context = no context). libgettextpo "rejects" a file when it reports any error (warnings do not count).
Classes: **A** same entries, **W** both load and entries differ (attributed as missing, extra, msgstr, plural,
fuzzy), **R** library fails where libgettextpo reads the file, **L** library loads a file libgettextpo rejects,
**B** both reject. A library run is killed after 20 s and counted as R ("HANG").

## Inputs

* `gen_cases.py` -> `cases.json`: 94 hand-written files in groups S syntax, E escapes, M multi-line strings,
  C contexts, P plurals, F flags, O obsolete entries, D duplicates, H charsets. An escaped NUL is not tested:
  libgettextpo returns C strings and cannot report one.
* `realworld/sources.tsv`: 400 `.po` files, one per package, from the Debian trixie `main` source packages whose
  build dependencies name gettext, intltool or po-debconf, taken in sha1(name) order (640 packages tried); in each,
  the `po/` or `debian/po/` file whose sha1(package/path) sorts lowest, macOS AppleDouble `._*` files excluded.
  Listed: package, version, path, sha256, size. `realworld/fetch_sources.sh` downloads them from sources.debian.org
  into git-ignored `results/.rw/`, which `run_all.sh` deletes after the run, because PO headers and comments carry
  translator names and addresses. Only the list and hashes are published; the real-world report keeps classes and
  difference kinds only (`--no-values`, quoted text in error messages replaced by "…"), and `realworld/why.py`
  counts file features without quoting content.

## Run

    PO_PY=/path/to/python-with-polib-and-babel CARGO=cargo ./run_all.sh

Outputs in `results/`: `cases.report.txt`, `cases.summary.json`, `cases.ref.json`, `cases.libs.json`,
`realworld.report.txt`, `realworld.summary.json`, `realworld.why.txt`, `versions.txt`. Two runs in this tree and one
from a clean `git archive` export gave byte-identical results.
