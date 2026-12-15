#!/usr/bin/env python3
"""Feature breakdown of the real-world patches. Usage: why.py rwcases.json rwref.json realworld.summary.json out.txt
Counts patch features (git or plain headers, text before the first header, timestamps, Index: lines, extended git
headers, binary parts, line ends, markers) and, for each library, the features of the patches where it deviates and
its error kinds with quoted text removed. No patch content is quoted."""
import json, re, sys
from collections import Counter
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); S = json.load(open(sys.argv[3]))
def feats(c):
    b = open(c["path"], "rb").read(); f = set(); ls = b.split(b"\n")
    first = next((i for i, l in enumerate(ls) if l.startswith((b"diff ", b"--- ", b"Index: "))), None)
    if any(l.startswith(b"diff --git ") for l in ls): f.add("git headers")
    else: f.add("plain headers")
    if first: f.add("text before the first header")
    if any(re.match(rb"(---|\+\+\+) \S.*\t", l) for l in ls): f.add("timestamps or tab in ---/+++ line")
    if any(l.startswith(b"Index: ") for l in ls): f.add("Index: lines")
    if any(l.startswith((b"rename from", b"copy from", b"old mode", b"new file mode", b"deleted file mode", b"similarity index")) for l in ls): f.add("extended git headers")
    if any(l.startswith((b"GIT binary patch", b"Binary files")) for l in ls): f.add("binary part")
    if b"\r\n" in b: f.add("CRLF")
    if any(l.startswith(b"\\ ") for l in ls): f.add("no-newline marker")
    if b and not b.endswith(b"\n"): f.add("no final newline")
    if b"\n-- \n" in b: f.add("e-mail signature")
    if re.search(rb"\n \S.*\|\s+\d+ [+-]+\n", b): f.add("diffstat")
    if sum(1 for l in ls if l.startswith(b"+++ ")) > 1: f.add("several files")
    if any(re.match(rb"(---|\+\+\+) \"", l) for l in ls): f.add("quoted paths")
    try: b.decode("utf-8")
    except UnicodeDecodeError: f.add("not UTF-8")
    if any(l.startswith(b"@@ ") for l in ls) is False: f.add("no hunk header")
    return f
F = {c["id"]: feats(c) for c in cases}; tot = Counter(x for s in F.values() for x in s)
ro = Counter(ref[c["id"]]["status"] if ref[c["id"]]["status"] == "ok" else "reject: " + re.sub(r" at line \d+.*| \(.*", "", ref[c["id"]]["message"]) for c in cases)
nf = Counter(min(len(ref[c["id"]].get("files", [])), 5) for c in cases)
with open(sys.argv[4], "w") as out:
    out.write(f"{len(cases)} patches. git apply: " + ", ".join(f"{k} {v}" for k, v in ro.most_common()) + "\n")
    out.write("files per patch (5 = 5 or more): " + ", ".join(f"{k}: {v}" for k, v in sorted(nf.items())) + "\n")
    out.write("features: " + "; ".join(f"{k} {v}" for k, v in sorted(tot.items())) + "\n")
    names = sorted({n for r in S["deviations"] for n in r["dev"]})
    for n in names:
        rows = [(r["id"], r["dev"][n]) for r in S["deviations"] if n in r["dev"]]
        out.write(f"\n{n}: deviates on {len(rows)} patches (" + ", ".join(f"{k} {v}" for k, v in sorted(Counter(d["cls"] for _, d in rows).items())) + ")\n")
        kinds = Counter(k for _, d in rows for k in d["bad"])
        if kinds: out.write("  difference kinds: " + ", ".join(f"{k} {v}" for k, v in sorted(kinds.items())) + "\n")
        ek = Counter(d["kind"] for _, d in rows if d.get("kind"))
        if ek: out.write("  error kinds: " + "; ".join(f"{a} ({b})" for a, b in ek.most_common()) + "\n")
        k = Counter(x for i, _ in rows for x in F[i])
        out.write("  features in them: " + "; ".join(f"{a} {b}/{tot[a]}" for a, b in sorted(k.items())) + "\n")
print(open(sys.argv[4]).read())
