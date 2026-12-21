#!/usr/bin/env python3
"""Python adapters. Usage: adapt.py <lib> <listfile> <outfile>
<listfile>: one index path per line. Output: JSON {path: {status, error?, entries:[{path(hex), mode, oid, stage, skip, ita}]}}"""
import json, sys, os
lib, lst, outp = sys.argv[1:4]
files = [l.rstrip("\n") for l in open(lst) if l.strip()]
res = {}

def E(path, mode, oid, stage, skip=None, ita=None):
    if isinstance(path, str): path = path.encode("utf-8", "surrogateescape")
    return dict(path=path.hex(), mode="%06o" % mode, oid=oid, stage=stage, skip=skip, ita=ita)

for f in files:
    try:
        if lib == "dulwich":
            import dulwich.index as di
            with open(f, "rb") as fh:
                d, version, exts = di.read_index_dict_with_version(fh)
            ents = []
            for e in di.read_index(open(f, "rb")):
                stage = (e.flags >> 12) & 3
                skip = bool(e.extended_flags & 0x4000) if e.extended_flags is not None else False
                ita = bool(e.extended_flags & 0x2000) if e.extended_flags is not None else False
                ents.append(E(e.name, e.mode, (e.sha.decode() if len(e.sha) == 40 else e.sha.hex()) if isinstance(e.sha, bytes) else str(e.sha), stage, skip, ita))
            res[f] = dict(status="ok", entries=ents, version=version)
        elif lib == "gitpython":
            import git.index.fun as gf
            with open(f, "rb") as fh:
                version, entries, ext, sha = gf.read_cache(fh)
            ents = []
            for (path, stage), ie in entries.items():
                ents.append(E(ie.path, ie.mode, ie.hexsha, ie.stage, bool(ie.skip_worktree), bool(ie.intent_to_add)))
            res[f] = dict(status="ok", entries=ents, version=version)
        elif lib == "pygit2":
            import pygit2
            ix = pygit2.Index(f); ix.read()
            stages = {}
            if ix.conflicts is not None:
                for c in ix.conflicts:
                    for s, e in zip((1, 2, 3), c):
                        if e is not None: stages[(e.path, str(e.id))] = s
            ents = []
            for e in ix:
                st = stages.get((e.path, str(e.id)), 0)
                ents.append(E(e.path, e.mode, str(e.id), st, None, None))
            res[f] = dict(status="ok", entries=ents)
        else:
            raise SystemExit("unknown lib")
    except BaseException as ex:
        res[f] = dict(status="error", error=(type(ex).__name__ + ": " + str(ex))[:200], entries=[])
json.dump(res, open(outp, "w"), indent=0, sort_keys=True)
