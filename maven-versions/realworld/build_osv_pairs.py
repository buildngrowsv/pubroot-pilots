#!/usr/bin/env python3
"""Build scanner-style pairs from the OSV Maven export (https://osv-vulnerabilities.storage.googleapis.com/Maven/all.zip,
fetched 2026-12-01 10:30 EST; sha256 in osv_maven.sha256). For every affected Maven package with an enumerated
'versions' list and every ECOSYSTEM range 'fixed' event of that package: the pair (listed version, fixed version),
i.e. the comparison a scanner makes between an installed version and a fix. Distinct (package, a, b) triples, sorted,
written as osv_pairs.tsv.gz. Usage: build_osv_pairs.py all.zip"""
import gzip, json, sys, zipfile
z = zipfile.ZipFile(sys.argv[1]); pairs = set()
for nm in z.namelist():
    j = json.loads(z.read(nm))
    for a in j.get("affected", []):
        if a.get("package", {}).get("ecosystem") != "Maven": continue
        vs = a.get("versions", []); name = a["package"]["name"]
        for r in a.get("ranges", []):
            if r.get("type") != "ECOSYSTEM": continue
            for e in r.get("events", []):
                if "fixed" in e:
                    for v in vs:
                        if v != e["fixed"]: pairs.add((name, v, e["fixed"]))
bad = [p for p in pairs if any("\t" in x or "\n" in x for x in p)]
pairs -= set(bad)
with gzip.GzipFile("osv_pairs.tsv.gz", "wb", mtime=0) as f:
    f.write("".join(f"{n}\t{a}\t{b}\n" for n, a, b in sorted(pairs)).encode())
print(len(pairs), "pairs;", len({p[0] for p in pairs}), "packages;", len(bad), "dropped (tab/newline)")
