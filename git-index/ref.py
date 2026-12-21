#!/usr/bin/env python3
"""Reference: git ls-files --stage -z --debug with GIT_INDEX_FILE pointing at the case file, run inside a fresh
SHA-1 repository. Usage: ref.py <cases.json> <cases dir> <out.json>
Output per case: status ok|error, rc, stderr (first line), entries [{path (hex), mode (octal), oid, stage, flags (hex)}]
in the order git prints them."""
import json, os, re, subprocess, sys, tempfile, shutil
cases = json.load(open(sys.argv[1])); cdir = sys.argv[2]
repo = tempfile.mkdtemp(prefix="giref-"); subprocess.run(["git", "init", "-q", repo], check=True)
gitdir = os.path.join(repo, ".git")
out = {}
for c in cases:
    idx = os.path.abspath(os.path.join(cdir, c["id"] + ".idx"))
    for f in os.listdir(gitdir):
        if f.startswith("sharedindex."): os.remove(os.path.join(gitdir, f))
    env = dict(os.environ, LC_ALL="C", GIT_DIR=gitdir, GIT_INDEX_FILE=idx, GIT_CONFIG_NOSYSTEM="1")
    p = subprocess.run(["git", "ls-files", "--stage", "-z", "--debug"], cwd=repo, env=env, capture_output=True)
    err = p.stderr.decode(errors="replace").strip().split("\n")
    err = [e for e in err if not e.startswith("hint:")]
    rec = dict(rc=p.returncode, stderr=err[0] if err and err[0] else "")
    if p.returncode != 0:
        rec.update(status="error", entries=[])
    else:
        ents = []; bad = None; pos = 0; data = p.stdout
        while pos < len(data):
            m = re.compile(rb"(\d{6}) ([0-9a-f]{40}) (\d)\t").match(data, pos)
            if not m: bad = "unparsable output"; break
            z = data.index(b"\0", m.end())
            path = data[m.end():z]
            fl = data.find(b"flags: ", z); nl = data.find(b"\n", fl)
            dbg = data[z:nl if nl >= 0 else len(data)]
            fm = re.search(rb"flags: ([0-9a-f]+)", dbg)
            ents.append(dict(path=path.hex(), mode=m.group(1).decode(), oid=m.group(2).decode(), stage=int(m.group(3)),
                             flags=fm.group(1).decode() if fm else None))
            pos = len(data) if nl < 0 else nl + 1
        if bad: rec.update(status="error", entries=[], stderr=bad)
        elif not ents and any(e.startswith("error: invalid object") for e in err):
            rec.update(status="error", entries=[], stderr=[e for e in err if e.startswith("error: invalid object")][0] + " (git lists no entry)")
        else: rec.update(status="ok", entries=ents)
    out[c["id"]] = rec
shutil.rmtree(repo)
json.dump(out, open(sys.argv[3], "w"), indent=0, sort_keys=True)
print(sum(1 for r in out.values() if r["status"] == "ok"), "ok of", len(out))
