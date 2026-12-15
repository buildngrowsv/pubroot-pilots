#!/usr/bin/env python3
"""Reference: GNU gettext 0.23.1 libgettextpo (the PO reader of the gettext tools), loaded with ctypes from the Debian
trixie build fetched by tools/get_gettext.sh. Usage: ref.py cases.json out.json | ref.py --one file.po
Per file: status "ok" or "reject" (any error reported by the reader), the reader's messages, and every message in every
domain: context, msgid, msgid_plural, msgstr list, fuzzy, obsolete. libgettextpo returns strings as stored in the file;
they are decoded with the charset declared in the header entry (as msgfmt does when it converts to UTF-8), UTF-8 when
none is declared or the declaration is the CHARSET placeholder; undecodable bytes become U+FFFD."""
import base64, codecs, ctypes as C, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "tools/gettext/usr/lib/x86_64-linux-gnu/libgettextpo.so.0")
def charset_of(hdr):
    m = re.search(rb"charset=\s*([^\s;\\]+)", hdr or b"")
    cs = m.group(1).decode("ascii", "replace") if m else ""
    try: codecs.lookup(cs); return cs
    except LookupError: return "utf-8"
def one(path):
    g = C.CDLL(LIB); P = C.c_void_p
    XE = C.CFUNCTYPE(None, C.c_int, P, C.c_char_p, C.c_size_t, C.c_size_t, C.c_int, C.c_char_p)
    XE2 = C.CFUNCTYPE(None, C.c_int, P, C.c_char_p, C.c_size_t, C.c_size_t, C.c_int, C.c_char_p, P, C.c_char_p, C.c_size_t, C.c_size_t, C.c_int, C.c_char_p)
    msgs = []
    def emit(sev, text, line):
        msgs.append(dict(severity=["warning", "error", "fatal"][sev] if 0 <= sev <= 2 else str(sev), line=line, text=(text or b"").decode("utf-8", "replace")))
        if sev == 2: print(json.dumps(dict(status="reject", messages=msgs, entries=[]))); sys.stdout.flush(); os._exit(0)
    xe = XE(lambda sev, m, fn, ln, col, ml, t: emit(sev, t, ln))
    xe2 = XE2(lambda sev, m1, f1, l1, c1, ml1, t1, m2, f2, l2, c2, ml2, t2: emit(sev, (t1 or b"") + b" / " + (t2 or b""), l1))
    class H(C.Structure): _fields_ = [("xerror", XE), ("xerror2", XE2)]
    h = H(xe, xe2)
    for fn, rt, at in [("po_file_read_v3", P, [C.c_char_p, C.POINTER(H)]), ("po_file_domains", C.POINTER(C.c_char_p), [P]),
                       ("po_message_iterator", P, [P, C.c_char_p]), ("po_next_message", P, [P]),
                       ("po_message_msgctxt", C.c_char_p, [P]), ("po_message_msgid", C.c_char_p, [P]), ("po_message_msgid_plural", C.c_char_p, [P]),
                       ("po_message_msgstr", C.c_char_p, [P]), ("po_message_msgstr_plural", C.c_char_p, [P, C.c_int]),
                       ("po_message_is_fuzzy", C.c_int, [P]), ("po_message_is_obsolete", C.c_int, [P])]:
        f = getattr(g, fn); f.restype = rt; f.argtypes = at
    fh = g.po_file_read_v3(path.encode(), C.byref(h))
    if not fh: return dict(status="reject", messages=msgs + [dict(severity="fatal", line=0, text="po_file_read returned NULL")], entries=[])
    raw = []; doms = g.po_file_domains(fh); i = 0
    while doms[i]:
        d = doms[i]; it = g.po_message_iterator(fh, d)
        while True:
            m = g.po_next_message(it)
            if not m: break
            pl = g.po_message_msgid_plural(m)
            if pl is not None:
                strs = []; k = 0
                while True:
                    s = g.po_message_msgstr_plural(m, k)
                    if s is None: break
                    strs.append(s); k += 1
            else: strs = [g.po_message_msgstr(m)]
            raw.append(dict(domain=d, ctx=g.po_message_msgctxt(m), id=g.po_message_msgid(m), plural=pl, strs=strs,
                            fuzzy=bool(g.po_message_is_fuzzy(m)), obsolete=bool(g.po_message_is_obsolete(m))))
        i += 1
    hdr = next((r["strs"][0] for r in raw if r["id"] == b"" and r["ctx"] is None and not r["obsolete"]), b"")
    cs = charset_of(hdr); dec = lambda b: None if b is None else b.decode(cs, "replace")
    ents = [dict(domain=r["domain"].decode(), ctx=dec(r["ctx"]), id=dec(r["id"]), plural=dec(r["plural"]), str=[dec(s) for s in r["strs"]],
                 fuzzy=r["fuzzy"], obsolete=r["obsolete"]) for r in raw]
    ents = [e for e in ents if not (e["id"] == "" and e["ctx"] is None and not e["obsolete"])]  # header entry: not compared
    bad = any(x["severity"] != "warning" for x in msgs)
    return dict(status="reject" if bad else "ok", charset=cs, messages=msgs, entries=ents)
sys.path.insert(0, HERE); from common import write_case
def main():
    if sys.argv[1] == "--one": print(json.dumps(one(sys.argv[2]))); return
    cases = json.load(open(sys.argv[1])); out = {}
    with tempfile.TemporaryDirectory() as d:
        for c in cases:
            p = write_case(d, c)
            r = subprocess.run([sys.executable, __file__, "--one", p], capture_output=True, text=True, timeout=60)
            try: out[c["id"]] = json.loads(r.stdout.strip().split("\n")[-1])
            except Exception: out[c["id"]] = dict(status="reject", messages=[dict(severity="crash", line=0, text=r.stderr[-300:])], entries=[])
            if os.environ.get("REF_MSGFMT", "1") == "1":  # what msgfmt (default options) compiles: exit status only
                mf = os.path.join(HERE, "tools/gettext/usr/bin/msgfmt")
                env = dict(os.environ, LD_LIBRARY_PATH=os.path.join(HERE, "tools/gettext/usr/lib/x86_64-linux-gnu"), LC_ALL="C.UTF-8")
                out[c["id"]]["msgfmt_rc"] = subprocess.run([mf, "-o", os.devnull, p], capture_output=True, env=env).returncode
    json.dump(out, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
if __name__ == "__main__": main()
