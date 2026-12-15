#!/usr/bin/env python3
"""Write cases.json: hand-written PO files in nine groups. No expected values: GNU gettext (libgettextpo) is the oracle.
Groups: S syntax, E escapes, M multi-line strings, C contexts, P plurals, F flags, O obsolete and previous entries,
D duplicates, H header and charset."""
import base64, json, os
HDR = 'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n"Plural-Forms: nplurals=2; plural=(n != 1);\\n"\n\n'
C = []
def add(cid, desc, body="", hdr=True, raw=None):
    data = raw if raw is not None else ((HDR if hdr else "") + body).encode("utf-8")
    C.append(dict(id=cid, group=cid[0], desc=desc, b64=base64.b64encode(data).decode()))
E1 = 'msgid "Open"\nmsgstr "Öffnen"\n'
# S syntax
add("S001", "baseline one entry", E1)
add("S002", "baseline two entries", E1 + '\nmsgid "Close"\nmsgstr "Schließen"\n')
add("S003", "no header", E1, hdr=False)
add("S004", "untranslated entry", 'msgid "Open"\nmsgstr ""\n')
add("S005", "comments of every kind", '# translator\n#. extracted\n#: src/a.c:10 src/b.c:20\n' + E1)
add("S006", "CRLF line endings", raw=(HDR + E1).replace("\n", "\r\n").encode())
add("S007", "UTF-8 byte order mark", raw=b"\xef\xbb\xbf" + (HDR + E1).encode())
add("S008", "no final newline", E1.rstrip("\n"))
add("S009", "no blank line between entries", E1 + 'msgid "Close"\nmsgstr "Schließen"\n')
add("S010", "several blank lines between entries", E1 + '\n\n\n\nmsgid "Close"\nmsgstr "Schließen"\n')
add("S011", "tab between keyword and string", 'msgid\t"Open"\nmsgstr\t"Öffnen"\n')
add("S012", "no space between keyword and string", 'msgid"Open"\nmsgstr"Öffnen"\n')
add("S013", "leading spaces before keywords", '  msgid "Open"\n  msgstr "Öffnen"\n')
add("S014", "upper-case keyword", 'MSGID "Open"\nmsgstr "Öffnen"\n')
add("S015", "missing msgstr", 'msgid "Open"\n\nmsgid "Close"\nmsgstr "Schließen"\n')
add("S016", "msgstr before msgid", 'msgstr "Öffnen"\nmsgid "Open"\n')
add("S017", "unquoted string", 'msgid Open\nmsgstr "Öffnen"\n')
add("S018", "unterminated string", 'msgid "Open\nmsgstr "Öffnen"\n')
add("S019", "trailing text after string", 'msgid "Open" x\nmsgstr "Öffnen"\n')
add("S020", "comment without space after #", '#translator\n#,fuzzy\n' + E1)
add("S021", "empty file", "", hdr=False)
add("S022", "only header", "")
add("S023", "domain directive", 'domain "other"\n' + E1)
add("S024", "trailing spaces after string", 'msgid "Open"  \nmsgstr "Öffnen"\t\n')
add("S025", "comment line inside an entry", 'msgid "Open"\n# note\nmsgstr "Öffnen"\n')
# E escapes
for i, (d, s) in enumerate([("newline and tab", "a\\nb\\tc"), ("quote and backslash", 'say \\"hi\\" \\\\ back'),
                            ("bell backspace formfeed vtab cr", "\\a\\b\\f\\v\\r"), ("octal escape", "\\101\\102"),
                            ("hex escape", "\\x41\\x42"), ("invalid escape \\q", "a\\qb"), ("escaped apostrophe", "a\\'b"),
                            ("three-digit octal then digit", "\\1011"), ("single trailing backslash", "ab\\")], 1):
    add(f"E{30+i:03d}", d, f'msgid "Key{i}"\nmsgstr "{s}"\n')
add("E040", "escape in msgid", 'msgid "a\\tb"\nmsgstr "x"\n')
# M multi-line
add("M041", "multi-line msgstr", 'msgid "Long"\nmsgstr ""\n"first "\n"second"\n')
add("M042", "multi-line msgid", 'msgid ""\n"Long "\n"key"\nmsgstr "Lang"\n')
add("M043", "continuation with leading spaces", 'msgid "Long"\nmsgstr "a"\n   "b"\n')
add("M044", "empty continuation strings", 'msgid "Long"\nmsgstr ""\n""\n"x"\n""\n')
add("M045", "continuation after blank line", 'msgid "Long"\nmsgstr "a"\n\n"b"\n')
add("M046", "very long single line", 'msgid "Long"\nmsgstr "' + "x" * 5000 + '"\n')
# C contexts
add("C047", "context", 'msgctxt "menu"\n' + E1)
add("C048", "empty context", 'msgctxt ""\n' + E1)
add("C049", "same msgid, two contexts", 'msgctxt "menu"\n' + E1 + '\nmsgctxt "door"\nmsgid "Open"\nmsgstr "Offen"\n')
add("C050", "same msgid, with and without context", E1 + '\nmsgctxt "door"\nmsgid "Open"\nmsgstr "Offen"\n')
add("C051", "multi-line context", 'msgctxt ""\n"me"\n"nu"\n' + E1)
add("C052", "context with escape", 'msgctxt "a\\tb"\n' + E1)
add("C053", "context after msgid", 'msgid "Open"\nmsgctxt "menu"\nmsgstr "Öffnen"\n')
add("C054", "context with EOT character", 'msgctxt "a\\004b"\n' + E1)
# P plurals
P = 'msgid "file"\nmsgid_plural "files"\n'
add("P055", "plural", P + 'msgstr[0] "Datei"\nmsgstr[1] "Dateien"\n')
add("P056", "plural, three forms", P + 'msgstr[0] "a"\nmsgstr[1] "b"\nmsgstr[2] "c"\n')
add("P057", "plural, one form only", P + 'msgstr[0] "Datei"\n')
add("P058", "plural, indexes out of order", P + 'msgstr[1] "Dateien"\nmsgstr[0] "Datei"\n')
add("P059", "plural, index gap", P + 'msgstr[0] "Datei"\nmsgstr[2] "Dateien"\n')
add("P060", "plural with plain msgstr", P + 'msgstr "Datei"\n')
add("P061", "singular with msgstr[0]", 'msgid "file"\nmsgstr[0] "Datei"\n')
add("P062", "plural, empty translations", P + 'msgstr[0] ""\nmsgstr[1] ""\n')
add("P063", "plural, first form empty", P + 'msgstr[0] ""\nmsgstr[1] "Dateien"\n')
add("P064", "plural with context", 'msgctxt "x"\n' + P + 'msgstr[0] "Datei"\nmsgstr[1] "Dateien"\n')
add("P065", "space inside index", P + 'msgstr[ 0 ] "Datei"\nmsgstr[1] "Dateien"\n')
add("P066", "duplicate index", P + 'msgstr[0] "a"\nmsgstr[0] "b"\n')
add("P067", "plural, no Plural-Forms header", 'msgid ""\nmsgstr "Content-Type: text/plain; charset=UTF-8\\n"\n\n' + P + 'msgstr[0] "Datei"\nmsgstr[1] "Dateien"\n', hdr=False)
# F flags
add("F068", "fuzzy entry", '#, fuzzy\n' + E1)
add("F069", "fuzzy with other flags", '#, fuzzy, c-format\n' + E1)
add("F070", "c-format then fuzzy", '#, c-format, fuzzy\n' + E1)
add("F071", "two flag lines", '#, c-format\n#, fuzzy\n' + E1)
C.append(dict(id="F072", group="F", desc="fuzzy header", b64=base64.b64encode(('#, fuzzy\n' + HDR + E1).encode()).decode()))
add("F073", "flag with extra spaces", '#,   fuzzy  \n' + E1)
add("F074", "upper-case Fuzzy", '#, Fuzzy\n' + E1)
add("F075", "no-c-format flag", '#, no-c-format\n' + E1)
# O obsolete / previous
add("O076", "obsolete entry", E1 + '\n#~ msgid "Old"\n#~ msgstr "Alt"\n')
add("O077", "obsolete entry with context", E1 + '\n#~ msgctxt "x"\n#~ msgid "Old"\n#~ msgstr "Alt"\n')
add("O078", "obsolete multi-line", E1 + '\n#~ msgid "Old"\n#~ msgstr ""\n#~ "A"\n#~ "lt"\n')
add("O079", "obsolete fuzzy", E1 + '\n#, fuzzy\n#~ msgid "Old"\n#~ msgstr "Alt"\n')
add("O080", "obsolete plural", E1 + '\n#~ msgid "file"\n#~ msgid_plural "files"\n#~ msgstr[0] "Datei"\n#~ msgstr[1] "Dateien"\n')
add("O081", "previous msgid", '#, fuzzy\n#| msgid "Opn"\n' + E1)
add("O082", "previous msgctxt and msgid", '#, fuzzy\n#| msgctxt "m"\n#| msgid "Opn"\n' + E1)
add("O083", "obsolete with previous msgid", E1 + '\n#~| msgid "Ol"\n#~ msgid "Old"\n#~ msgstr "Alt"\n')
add("O084", "obsolete same msgid as active", E1 + '\n#~ msgid "Open"\n#~ msgstr "Alt"\n')
add("O085", "obsolete without space after ~", E1 + '\n#~msgid "Old"\n#~msgstr "Alt"\n')
# D duplicates
add("D086", "duplicate msgid", E1 + '\nmsgid "Open"\nmsgstr "Auf"\n')
add("D087", "duplicate msgid and context", 'msgctxt "m"\n' + E1 + '\nmsgctxt "m"\nmsgid "Open"\nmsgstr "Auf"\n')
add("D088", "same msgid, singular and plural", 'msgid "file"\nmsgstr "Datei"\n\n' + P + 'msgstr[0] "Datei"\nmsgstr[1] "Dateien"\n')
add("D089", "second header entry", E1 + '\nmsgid ""\nmsgstr "X: y\\n"\n')
# H header and charset
def h(cs): return f'msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset={cs}\\n"\n\n'
add("H090", "ISO-8859-1 charset", "", raw=(h("ISO-8859-1") + 'msgid "Open"\nmsgstr "Öffnen"\n').encode("latin-1"))
add("H091", "charset placeholder CHARSET with ASCII", h("CHARSET") + 'msgid "Open"\nmsgstr "Auf"\n', hdr=False)
add("H092", "charset placeholder CHARSET with non-ASCII", h("CHARSET") + E1, hdr=False)
add("H093", "no Content-Type, non-ASCII", 'msgid ""\nmsgstr "Language: de\\n"\n\n' + E1, hdr=False)
add("H094", "UTF-8 bytes declared ISO-8859-1", h("ISO-8859-1") + E1, hdr=False)
add("H095", "Latin-1 bytes declared UTF-8", "", raw=(h("UTF-8") + 'msgid "Open"\nmsgstr "Öffnen"\n').encode("latin-1"))
add("H096", "lower-case charset name", h("utf-8") + E1, hdr=False)
add("H097", "KOI8-R charset", "", raw=(h("KOI8-R") + 'msgid "Open"\nmsgstr "Открыть"\n').encode("koi8-r"))
add("H098", "header not first", E1 + '\n' + HDR.rstrip("\n") + "\n", hdr=False)
add("H099", "header with continuation lines and spaces", 'msgid ""\nmsgstr ""\n"Content-Type: text/plain;  charset = UTF-8\\n"\n\n' + E1, hdr=False)
C.sort(key=lambda c: c["id"])
assert len({c["id"] for c in C}) == len(C)
json.dump(C, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cases.json"), "w"), indent=0)
print(len(C), "cases")
