#!/usr/bin/env python3
"""For each artifact in a pair set, which version does each comparator pick as the newest of the versions compared
(the 80 most recent in metadata order)? Usage: latest.py rw_cases.json ref.json libs.json > latest.txt
A version is newest for a comparator if no other version compares greater than it. Reports artifacts where a library's
set of newest versions differs from maven-artifact 3.9.16's."""
import json, sys, collections
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3]))
for key, name in (("m385", "maven-artifact 3.8.5"), ("m4rc7", "maven-artifact 4.0.0-rc-7")):
    libs[name] = {i: r[key] for i, r in ref.items()}
libs = dict(sorted(libs.items())); libs = {"maven-artifact 3.9.16": {i: r["rel"] for i, r in ref.items()}, **libs}
by = collections.defaultdict(list)
for c in cases: by[c["art"]].append(c)
diff = collections.Counter(); lines = []
for art, cs in by.items():
    vs = sorted({c["a"] for c in cs} | {c["b"] for c in cs})
    tops = {}
    for lib, m in libs.items():
        beaten = set()
        for c in cs:
            r = m.get(c["id"])
            if r == "<": beaten.add(c["a"])
            elif r == ">": beaten.add(c["b"])
            elif r not in ("=",): beaten.update()  # errors and inconsistencies beat nothing
        tops[lib] = sorted(set(vs) - beaten)
    base = tops["maven-artifact 3.9.16"]
    for lib, t in tops.items():
        if t != base:
            diff[lib] += 1; lines.append(f"  {art}: {lib} picks {t[:4]} where 3.9.16 picks {base[:4]}")
print(f"artifacts: {len(by)}; newest-version disagreements with maven-artifact 3.9.16:")
for lib in libs:
    if lib != "maven-artifact 3.9.16": print(f"  {lib}: {diff[lib]}")
print("\n".join(lines))
