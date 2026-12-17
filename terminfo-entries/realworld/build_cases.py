#!/usr/bin/env python3
"""Build a case file from realworld/sources.tsv and the extracted tree results/.rw/x. Usage: build_cases.py out.json"""
import base64, csv, hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); X = os.path.join(HERE, "..", "results", ".rw", "x")
cases = []
for i, r in enumerate(csv.DictReader(open(os.path.join(HERE, "sources.tsv")), delimiter="\t"), 1):
    b = open(os.path.join(X, r["path"]), "rb").read(); assert hashlib.sha256(b).hexdigest() == r["sha256"], r["path"]
    cases.append(dict(id=f"r{i:04d}", kind="debian", desc=r["path"], b64=base64.b64encode(b).decode()))
json.dump(cases, open(sys.argv[1], "w")); print(len(cases), "real-world entries", file=sys.stderr)
