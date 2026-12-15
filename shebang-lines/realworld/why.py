#!/usr/bin/env python3
"""Feature breakdown of the real-world first lines. Usage: why.py rwcases.json rwref.json realworld.summary.json out.txt
Counts shebang shapes (env forms, argument word counts, whitespace, interpreters) and, for each library, the shapes
of the files where it deviates. Interpreter names are counted because they are program names, not file content."""
import json, re, sys
from collections import Counter
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); S = json.load(open(sys.argv[3]))
def shape(c):
    h = open(c["path"], "rb").read().split(b"\n", 1)[0]; f = set(); line = h[2:]
    w = line.split()
    if line[:1] in (b" ", b"\t"): f.add("whitespace after #!")
    if h.endswith(b"\r"): f.add("CR at end of line")
    if re.search(rb"[ \t]$", h): f.add("trailing whitespace")
    if w and w[0].endswith(b"/env"):
        f.add("env form"); 
        if len(w) > 1 and w[1].startswith(b"-S"):
            f.add("env -S")
            if re.search(rb"['\"]", line): f.add("env -S with quotes")
            if any(b"=" in x and not x.startswith(b"-") for x in w[2:3]): f.add("env -S with VAR=value")
            if len(w) > 3 or (w[1] != b"-S" and len(w) > 2): f.add("env -S with two or more words after the program")
        elif len(w) > 2: f.add("env with more than one word (no -S)")
    elif len(w) > 2: f.add("two or more argument words")
    elif len(w) == 2: f.add("one argument word")
    if b"\t" in line.strip(): f.add("tab inside the line")
    return f
F = {c["id"]: shape(c) for c in cases}; tot = Counter(x for s in F.values() for x in s)
st = Counter(ref[c["id"]]["status"] for c in cases)
progs = Counter(ref[c["id"]].get("program", ref[c["id"]]["status"]) for c in cases)
with open(sys.argv[4], "w") as out:
    out.write(f"{len(cases)} files. What ran: " + ", ".join(f"{k} {v}" for k, v in progs.most_common()) + "\n")
    out.write("outcomes: " + ", ".join(f"{k} {v}" for k, v in st.most_common()) + "\n")
    out.write("shapes: " + "; ".join(f"{k} {v}" for k, v in sorted(tot.items())) + "\n")
    names = sorted({n for r in S["deviations"] for n in r["dev"]})
    for n in names:
        rows = [(r["id"], r["dev"][n]["cls"]) for r in S["deviations"] if n in r["dev"]]
        out.write(f"\n{n}: deviates on {len(rows)} files (" + ", ".join(f"{k} {v}" for k, v in sorted(Counter(c for _, c in rows).items())) + ")\n")
        k = Counter(x for i, _ in rows for x in F[i])
        pr = Counter(ref[i].get("program", ref[i]["status"]) for i, _ in rows)
        out.write("  what ran in them: " + ", ".join(f"{a} {b}" for a, b in pr.most_common()) + "\n")
        out.write("  shapes in them: " + "; ".join(f"{a} {b}/{tot[a]}" for a, b in sorted(k.items())) + "\n")
print(open(sys.argv[4]).read())
