#!/usr/bin/env python3
"""Turn the extracted files listed in sources.tsv into a case list of {id, group, note, path}."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); F = os.path.join(HERE, "..", "results", ".rw", "files")
cases = []
for l in open(os.path.join(HERE, "sources.tsv")):
    if l.startswith("#"): continue
    pkg, ver, _, _, path, _ = l.rstrip("\n").split("\t")
    cid = f"{pkg}__{os.path.basename(path)}"; p = os.path.join(F, cid)
    if os.path.exists(p): cases.append(dict(id=cid, group="", note=f"{pkg} {ver}", path=os.path.abspath(p)))
json.dump(cases, open(sys.argv[1], "w"), indent=0)
print(f"real-world cases: {len(cases)}", file=sys.stderr)
