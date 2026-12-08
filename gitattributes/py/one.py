#!/usr/bin/env python3
"""Python adapters. Usage: one.py {dulwich|pygit2} REPO < {"paths": [...], "names": [...]} -> {status, results} on stdout.
dulwich 1.2.22: Repo(repo).get_gitattributes(), the documented repository-level call (top-level file, subdirectory files,
.git/info/attributes). pygit2 1.21.0 (libgit2): Repository.get_attr
for each queried name (pygit2 has no call that lists all attributes of a path)."""
import json, os, sys
lib, repo = sys.argv[1], sys.argv[2]; q = json.load(sys.stdin)
def enc(v):
    if v is True: return "set"
    if v is False: return "unset"
    if v is None: return None
    if isinstance(v, bytes): v = v.decode("utf-8", "surrogateescape")
    return "value:" + v
res = {}
try:
    if lib == "dulwich":
        from dulwich.repo import Repo
        g = Repo(repo).get_gitattributes()
        for p in q["paths"]:
            try:
                m = g.match_path(p.encode("utf-8", "surrogateescape"))
                res[p] = {k.decode("utf-8", "surrogateescape"): enc(v) for k, v in m.items() if enc(v) is not None}
            except Exception as e:
                res[p] = {"__error__": f"{type(e).__name__}: {e}"[:160]}
    else:
        import pygit2
        r = pygit2.Repository(repo)
        for p in q["paths"]:
            d = {}
            try:
                for n in q["names"]:
                    v = enc(r.get_attr(p, n))
                    if v is not None: d[n] = v
                res[p] = d
            except Exception as e:
                res[p] = {"__error__": f"{type(e).__name__}: {e}"[:160]}
    print(json.dumps(dict(status="ok", results=res), ensure_ascii=False))
except Exception as e:
    print(json.dumps(dict(status=f"ERR: {type(e).__name__}: {e}"[:200], results={})))
