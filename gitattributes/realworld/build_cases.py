#!/usr/bin/env python3
"""Turn the downloaded attribute files into one case per repository. Usage: build_cases.py SRC_DIR out_cases.json
Each case holds the repository's .gitattributes files (top-level and nested, at the pinned commit) and the committed
path sample paths/<owner>__<repo>.txt. Case ids are the repository names."""
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__)); src = sys.argv[1]
rows = [l.rstrip("\n").split("\t") for l in open(os.path.join(here, "sources.tsv"))][1:]
cases = {}
for repo, commit, path, blob in rows:
    key = repo.replace("/", "__")
    c = cases.setdefault(repo, dict(id=key, group="", note=f"{repo}@{commit[:12]}", files={},
                                    paths=open(os.path.join(here, "paths", key + ".txt")).read().splitlines()))
    c["files"][path] = open(os.path.join(src, key, path), "rb").read().decode("utf-8", "surrogateescape")
json.dump(list(cases.values()), open(sys.argv[2], "w"), ensure_ascii=False)
print(f"{len(cases)} repositories, {len(rows)} attribute files, {sum(len(c['paths']) for c in cases.values())} paths", file=sys.stderr)
