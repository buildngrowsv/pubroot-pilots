#!/usr/bin/env python3
"""Turn the fetched real-world files into a case list of {id, group, desc, path}; no file content goes into the case
list. Usage: build_cases.py debian|github out.json"""
import hashlib, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(HERE, "..", "results")
cases = []
if sys.argv[1] == "debian":
    for pkg, ver, debp, debsha, path, sha in (l.rstrip("\n").split("\t") for l in open(os.path.join(HERE, "sources.tsv")) if not l.startswith("#")):
        f = os.path.join(R, ".rw", "files", f"{pkg}__{os.path.basename(path)}")
        if os.path.exists(f): cases.append(dict(id=pkg, group="", desc=f"{ver} {path}", path=os.path.abspath(f)))
else:
    for repo, commit, path, sha in (l.rstrip("\n").split("\t") for l in open(os.path.join(HERE, "sources_gh.tsv")) if not l.startswith("#")):
        f = os.path.join(R, ".rwgh", "files", hashlib.sha1(f"{repo}/{path}".encode()).hexdigest()[:16])
        if os.path.exists(f): cases.append(dict(id=f"{repo}:{path}", group="", desc=commit[:12], path=os.path.abspath(f)))
json.dump(cases, open(sys.argv[2], "w"), indent=0)
print(f"real-world cases: {len(cases)}", file=sys.stderr)
