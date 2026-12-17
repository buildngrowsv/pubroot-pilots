#!/usr/bin/env python3
"""Describe the real-world sample without values: format (magic), extended section, counts. Usage: stats.py cases.json ref.json"""
import base64, json, struct, sys
from collections import Counter
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); c = Counter()
for x in cases:
    b = base64.b64decode(x["b64"]); m = struct.unpack("<h", b[:2])[0]
    c["magic 0o%o" % (m & 0xffff)] += 1
    r = ref[x["id"]]
    if r["status"] == "ok":
        c["ref ok"] += 1
        c["setupterm cross-check: " + r.get("setupterm", "?")] += 1
        if r.get("ext"): c["has extended capabilities"] += 1
        if any(v > 32767 for v in r["nums"].values()): c["has a number > 32767"] += 1
        if any(int(h[i:i + 2], 16) >= 128 for h in r["strs"].values() for i in range(0, len(h), 2)): c["has a string byte >= 0x80"] += 1
        if len(r["names"]) == 1: c["single names field"] += 1
    else: c["ref reject"] += 1
print(len(cases), "entries"); [print(f"{k}: {v}") for k, v in sorted(c.items())]
