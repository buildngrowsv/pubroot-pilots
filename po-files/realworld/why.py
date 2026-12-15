#!/usr/bin/env python3
"""Feature breakdown for the real-world sample, publishing no file text. Usage: why.py rwcases.json rwref.json rwlibs.json realworld.summary.json out.txt
For each file, flags which PO features it uses (from the bytes and the libgettextpo reading). For each library, counts
how many files with each feature it reads differently (W) or fails on (R), next to how many files have the feature."""
import json, re, sys
from collections import Counter
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3]))
CLS = {(r["id"], n): d for r in json.load(open(sys.argv[4]))["deviations"] for n, d in r["dev"].items()}
def feats(c, r):
    b = open(c["path"], "rb").read(); f = set()
    if r.get("charset", "").lower().replace("_", "-") not in ("utf-8", "utf8"): f.add("charset other than UTF-8")
    if b.startswith(b"\xef\xbb\xbf"): f.add("byte order mark")
    if b"\r\n" in b: f.add("CRLF line ends")
    if any(e["obsolete"] for e in r["entries"]): f.add("obsolete entries (#~)")
    if re.search(rb"^#~\|", b, re.M): f.add("previous msgid on an obsolete entry (#~|)")
    if any(e["ctx"] is not None for e in r["entries"]): f.add("msgctxt")
    if any(e["plural"] is not None for e in r["entries"]): f.add("plural entries")
    if any(e["fuzzy"] for e in r["entries"]): f.add("fuzzy entries")
    if re.search(rb'\\(?:[abfv]|[0-7]|x[0-9A-Fa-f])', b): f.add("escapes beyond \\n \\t \\r \\\\ \\\"")
    if re.search(rb"^#,[^ \n]", b, re.M): f.add("flag line without space (#,fuzzy)")
    if re.search(rb'^msg\w+(?:\[\d+\])?\t', b, re.M): f.add("tab after keyword")
    if re.search(rb'"\n\n+"', b): f.add("string continued after a blank line")
    if re.search(rb'^msgstr "[^\n]*"\nmsg(?:ctxt|id) ', b, re.M): f.add("entries without a blank line between")
    return f
F = {c["id"]: feats(c, ref[c["id"]]) for c in cases}
names = sorted(next(iter(libs.values())).keys()); tot = Counter(x for s in F.values() for x in s)
with open(sys.argv[5], "w") as out:
    out.write(f"{len(cases)} files; libgettextpo reports an error in {sum(1 for c in cases if ref[c['id']]['status'] != 'ok')}\n")
    out.write("files using each feature: " + "; ".join(f"{k} {v}" for k, v in sorted(tot.items())) + "\n")
    for n in names:
        for cls, label in (("W", "reads differently"), ("R", "fails on")):
            ids = [i for (i, m), d in CLS.items() if m == n and d["cls"] == cls]
            if not ids: continue
            k = Counter(x for i in ids for x in F[i]); kinds = Counter(x for i in ids for x in CLS[(i, n)]["bad"])
            out.write(f"\n{n} {label} {len(ids)} readable files" + (f" (differences: " + ", ".join(f"{a} {b}" for a, b in sorted(kinds.items())) + ")" if kinds else "") + "\n")
            out.write("  features in them: " + "; ".join(f"{a} {b}/{tot[a]}" for a, b in sorted(k.items())) + "\n")
print(open(sys.argv[5]).read())
