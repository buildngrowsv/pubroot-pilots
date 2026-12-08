#!/usr/bin/env python3
"""Turn results/.rw/*.changelog into a case list of {id, group, path}; no file content goes into the case list."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); RW = os.path.join(HERE, "..", "results", ".rw")
rows = [l.split("\t") for l in open(os.path.join(HERE, "sources.tsv")) if not l.startswith("#")]
cases = [dict(id=p, group="", note=v, path=os.path.abspath(os.path.join(RW, p + ".changelog"))) for p, v, *_ in rows
         if os.path.exists(os.path.join(RW, p + ".changelog"))]
json.dump(cases, open(sys.argv[1], "w"), indent=0)
print(f"real-world cases: {len(cases)}", file=sys.stderr)
