#!/usr/bin/env python3
"""Build case files of unique TZ strings per set from results/.rw, checking every hash in sources.tsv.
Usage: build_cases.py <tzdata|posix_tz_db> out.json"""
import csv, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); X = os.path.join(HERE, "..", "results", ".rw")
want = sys.argv[1]; zones = json.load(open(os.path.join(X, "zones.json"))); seen = {}
for r in csv.DictReader(open(os.path.join(HERE, "sources.tsv")), delimiter="\t"):
    if r["set"] != want: continue
    if want == "tzdata":
        b = open(os.path.join(X, "x", r["name"]), "rb").read(); assert hashlib.sha256(b).hexdigest() == r["sha256"], r["name"]
        tz = b.rstrip(b"\n").rsplit(b"\n", 1)[-1].decode("latin-1") if b[4:5] >= b"2" else None
    else:
        tz = zones[r["name"]]; assert hashlib.sha256(tz.encode()).hexdigest() == r["sha256"], r["name"]
    if tz: seen.setdefault(tz, []).append(r["name"])
cases = [dict(id=f"{want[0]}{i:03d}", tz=t, desc=f"{len(n)} source(s), e.g. {sorted(n)[0]}", posix=None, n=len(n)) for i, (t, n) in enumerate(sorted(seen.items()), 1)]
json.dump(cases, open(sys.argv[2], "w")); print(len(cases), "unique strings from", sum(len(n) for n in seen.values()), want, file=sys.stderr)
