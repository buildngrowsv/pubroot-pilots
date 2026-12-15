#!/usr/bin/env python3
"""Turn results/.rw/files/* into a case list of {id, group, desc, path}; no file content goes into the case list."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); RW = os.path.join(HERE, "..", "results", ".rw", "files")
cases = []
for l in open(os.path.join(HERE, "sources.tsv")):
    if l.startswith("#"): continue
    pkg, ver, tarp, tarsha, path, sha, size = l.rstrip("\n").split("\t")
    f = os.path.join(RW, f"{pkg}.patch")
    if os.path.exists(f): cases.append(dict(id=pkg, group="", desc=f"{ver} {path}", path=os.path.abspath(f)))
json.dump(cases, open(sys.argv[1], "w"), indent=0)
print(f"real-world cases: {len(cases)}", file=sys.stderr)
