#!/usr/bin/env python3
"""Python adapter. Usage: run.py cases.json out.json. univers.versions.MavenVersion (univers 32.0.1)."""
import json, sys
from univers.versions import MavenVersion
def cmp(a, b):
    try: x, y = MavenVersion(a), MavenVersion(b)
    except Exception as e: return f"ERR: {type(e).__name__}: {str(e)[:120]}"
    try: return "<" if x < y else ">" if x > y else "=" if x == y else "INCOMPARABLE"
    except Exception as e: return f"ERR: {type(e).__name__}: {str(e)[:120]}"
cases = json.load(open(sys.argv[1]))
json.dump({"univers": {c["id"]: cmp(c["a"], c["b"]) for c in cases}}, open(sys.argv[2], "w"), indent=1, sort_keys=True)
