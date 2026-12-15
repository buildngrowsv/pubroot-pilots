#!/usr/bin/env python3
"""Turn results/.rw/*.po into a case list of {id, group, desc, path}; no file content goes into the case list."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); RW = os.path.join(HERE, "..", "results", ".rw")
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(HERE, "sources.tsv")) if not l.startswith("#")]
cases = [dict(id=p, group="", desc=f"{v} {path}", path=os.path.abspath(os.path.join(RW, p + ".po"))) for p, v, path, *_ in rows
         if os.path.exists(os.path.join(RW, p + ".po"))]
json.dump(cases, open(sys.argv[1], "w"), indent=0)
print(f"real-world cases: {len(cases)}", file=sys.stderr)
