#!/usr/bin/env python3
"""Counts of file features behind the real-world deviations, publishing no values.
Usage: why.py rwcases.json rwref.json rwlibs.json out.txt"""
import json, re, sys
from collections import Counter
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3]))
feat = Counter()
def main_group(t):
    m = re.search(r"^\[Desktop Entry\][^\n]*\n(.*?)(?=^\[|\Z)", t, re.S | re.M); return m.group(1) if m else ""
for c in cases:
    t = open(c["path"], "rb").read().decode("utf-8", "replace"); g = main_group(t); r = ref[c["id"]]
    f = set()
    if re.search(r"^[A-Za-z0-9-]+(\[[^\]]*\])?[ \t]+=", g, re.M): f.add("space before = in [Desktop Entry]")
    if re.search(r"^Name\[sr@latin\]=", g, re.M) and re.search(r"^Name\[sr\]=", g, re.M) and not re.search(r"^Name\[sr_RS", g, re.M):
        f.add("Name[sr] and Name[sr@latin], no Name[sr_RS*]")
    if r["values"].get("NoDisplay") or r["values"].get("Hidden"): f.add("NoDisplay=true or Hidden=true")
    if 5 in r["errors"].values(): f.add("a queried value GLib refuses (invalid escape or boolean)")
    if re.search(r"^(Categories|MimeType)=.*;[ \t]*$", g, re.M): f.add("Categories or MimeType ending in ;")
    if re.search(r"^Categories=.*[ \t];", g, re.M) or re.search(r"^Categories=.*[ \t]$", g, re.M): f.add("whitespace inside a Categories item")
    for x in f: feat[x] += 1
w = open(sys.argv[4], "w")
w.write(f"{len(cases)} files. Files with each feature:\n")
for x, k in sorted(feat.items(), key=lambda a: -a[1]): w.write(f"  {x}: {k}\n")
w.close(); print(open(sys.argv[4]).read())
