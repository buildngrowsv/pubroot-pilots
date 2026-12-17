#!/usr/bin/env python3
"""List the real-world inputs (no TZ strings, only where they come from and hashes): one row per TZif file in the
tzdata package (path, SHA-256 of the file) and one row per zone in posix_tz_db (zone name, SHA-256 of its string)."""
import hashlib, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); X = os.path.join(HERE, "..", "results", ".rw")
rows = []
for d, _, fs in os.walk(os.path.join(X, "x", "usr", "share", "zoneinfo")):
    for f in fs:
        p = os.path.join(d, f)
        if os.path.islink(p): continue
        b = open(p, "rb").read()
        if not b.startswith(b"TZif"): continue
        rows.append(("tzdata", os.path.relpath(p, os.path.join(X, "x")), hashlib.sha256(b).hexdigest()))
for k, v in json.load(open(os.path.join(X, "zones.json"))).items():
    rows.append(("posix_tz_db", k, hashlib.sha256(v.encode()).hexdigest()))
print("set\tname\tsha256")
for r in sorted(rows): print("\t".join(r))
