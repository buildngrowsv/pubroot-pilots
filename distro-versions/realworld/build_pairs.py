#!/usr/bin/env python3
"""Build real-world version pairs from public advisory data. Usage: build_pairs.py SRC_DIR
Inputs (fetched 2026-12-01 10:10 EST, sha256 in sources.txt; not stored here because of size):
  Debian security tracker JSON: for each source package, CVE and release in (bookworm, trixie) whose fixed_version is
    a real version (not '0' and not empty): the pair (current version in that release's repository, fixed_version),
    i.e. the comparison a scanner makes for an installed package.
  Alpine secdb v3.22 main.json + v3.22 main x86_64 APKINDEX: for each origin package, (APKINDEX version of a binary
    package built from it, each secfixes version other than '0').
  OSV AlmaLinux all.zip: for each ecosystem release and package, every pair of distinct 'fixed' versions in its
    advisories (all versions of the same package in one stream), capped at the 12 most recent advisories per package.
Pairs are de-duplicated per family and sorted. Writes rw_cases.json and rw_counts.json. No personal data is involved."""
import json, os, sys, tarfile, zipfile, io, itertools, collections
S = sys.argv[1]
def P(n): return os.path.join(S, n)
out = []
# Debian
d = json.load(open(P("security-tracker.debian.org_tracker_data_json")))
deb = set()
for pkg, cves in d.items():
    for cve, rec in cves.items():
        for rel, r in (rec.get("releases") or {}).items():
            if rel not in ("bookworm", "trixie"): continue
            fv = r.get("fixed_version"); cur = (r.get("repositories") or {}).get(rel)
            if fv and fv != "0" and cur: deb.add((cur, fv))
# Alpine
idx = {}
with tarfile.open(P("dl-cdn.alpinelinux.org_alpine_v3.22_main_x86_64_APKINDEX.tar.gz")) as t:
    txt = t.extractfile("APKINDEX").read().decode()
for blk in txt.split("\n\n"):
    f = dict(l.split(":", 1) for l in blk.splitlines() if len(l) > 2 and l[1] == ":")
    if "V" in f: idx.setdefault(f.get("o", f.get("P")), f["V"])
sec = json.load(open(P("secdb.alpinelinux.org_v3.22_main.json")))
apk = set()
for p in sec["packages"]:
    n = p["pkg"]["name"]; cur = idx.get(n)
    if not cur: continue
    for fv in p["pkg"].get("secfixes", {}):
        if fv and fv != "0": apk.add((cur, fv))
# AlmaLinux (OSV)
z = zipfile.ZipFile(P("osv-vulnerabilities.storage.googleapis.com_AlmaLinux_all.zip"))
per = collections.defaultdict(dict)
for nm in z.namelist():
    j = json.loads(z.read(nm))
    for a in j.get("affected", []):
        key = (a["package"]["ecosystem"], a["package"]["name"])
        for r in a.get("ranges", []):
            for e in r.get("events", []):
                if "fixed" in e: per[key].setdefault(e["fixed"], j.get("published", ""))
rpm = set()
for key, vs in per.items():
    recent = [v for v, _ in sorted(vs.items(), key=lambda kv: (kv[1], kv[0]))][-12:]
    for x, y in itertools.combinations(sorted(recent), 2): rpm.add((x, y))
for fam, s in (("deb", deb), ("rpm", rpm), ("apk", apk)):
    for k, (a, b) in enumerate(sorted(s)): out.append(dict(id=f"rw-{fam}-{k:06d}", fam=fam, a=a, b=b))
json.dump(out, open("rw_cases.json", "w"))
cnt = dict(deb=len(deb), rpm=len(rpm), apk=len(apk), alma_packages=len(per), alpine_secdb_packages=len(sec["packages"]))
json.dump(cnt, open("rw_counts.json", "w"), indent=1); print(cnt)
