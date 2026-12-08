#!/usr/bin/env python3
"""Shape breakdown for the real-world sample, publishing no field values. Usage: why.py rwref.json rwlibs.json out.txt
For every changelog that go-debian refuses, counts the shapes of the dpkg Date values that do not fit the layout
go-debian parses with ("Mon, 02 Jan 2006 15:04:05 -0700"), and counts package-name and version shapes that the
deb-changelog (npm) header pattern cannot match."""
import json, re, sys
from collections import Counter
ref = json.load(open(sys.argv[1])); libs = json.load(open(sys.argv[2]))
GO = re.compile(r"^[A-Z][a-z]{2}, \d{2} [A-Z][a-z]{2} \d{4} \d{2}:\d{2}:\d{2} [+-]\d{4}$")
def shape(d):
    if re.match(r"^[A-Z][a-z]{2},  \d ", d): return "day padded with a space (Mon,  1 Jan)"
    if re.match(r"^[A-Z][a-z]{2}, \d ", d): return "one-digit day, no padding (Mon, 1 Jan)"
    if re.match(r"^\d", d): return "no day of week"
    if re.match(r"^[A-Z][a-z]{3,},", d): return "full day name"
    if re.search(r"\d [A-Z][a-z]{3,} \d{4}", d): return "full month name"
    if re.search(r"[+-]\d{4} \(.*\)$", d): return "zone comment after offset"
    if not re.search(r"[+-]\d{4}$", d): return "no numeric offset"
    return "other"
go_files = Counter(); go_dates = Counter(); npm = Counter(); n_go = 0
for cid, r in ref.items():
    if libs[cid]["go-debian"]["status"] != "ok":
        n_go += 1; seen = set()
        for e in r["entries"]:
            d = e.get("date") or ""
            if d and not GO.match(d): s = shape(d); go_dates[s] += 1; seen.add(s)
        for s in seen: go_files[s] += 1
    why = set()
    for e in r["entries"]:
        if not re.fullmatch(r"\w+", e.get("source") or ""): why.add("source name has - . or +")
        if ":" in (e.get("version") or ""): why.add("epoch in version")
        if not re.fullmatch(r"\w+", (e.get("distribution") or "x").split(" ")[0]): why.add("distribution has - or several")
        if not re.match(r"^[A-Za-z0-9_]+ [A-Za-z0-9_]+ <", e.get("maintainer") or ""): why.add("maintainer not two ASCII words")
    why = sorted(why)
    if libs[cid]["deb-changelog (npm)"]["status"] != "ok": npm[", ".join(why) or "other"] += 1
with open(sys.argv[3], "w") as f:
    f.write(f"go-debian refuses {n_go} changelogs. Date shapes it cannot parse (files containing the shape / dated entries with it):\n")
    for s, n in go_files.most_common(): f.write(f"  {s}: {n} files / {go_dates[s]} entries\n")
    f.write(f"\ndeb-changelog (npm) refusals: the header and trailer shapes present in the file that its pattern cannot match ({sum(npm.values())} files):\n")
    for s, n in npm.most_common(): f.write(f"  {s}: {n}\n")
print(open(sys.argv[3]).read())
