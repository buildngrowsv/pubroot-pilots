#!/usr/bin/env python3
"""Reference: git apply --numstat -z (and --summary) on each patch, outside any repository. Usage: ref.py cases.json out.json
Per case: status ok with files = [[path, added, deleted], ...] in patch order (added/deleted "-" for binary) and the
--summary lines, or status reject with git's first error line. git runs with system and global config disabled."""
import json, os, subprocess, sys, tempfile
from common import write_tmp
ENV = dict(PATH=os.environ["PATH"], LC_ALL="C", HOME="/nonexistent", GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null")
GIT = os.environ.get("UD_GIT", "git")
def run(args, p, cwd):
    return subprocess.run([GIT, "apply"] + args + [p], capture_output=True, env=ENV, cwd=cwd, timeout=30)
def main():
    cases = json.load(open(sys.argv[1])); out = {}
    cwd = tempfile.mkdtemp(prefix="udiff-cwd-")
    for c in cases:
        p = write_tmp(c)
        try:
            r = run(["--numstat", "-z"], p, cwd)
            if r.returncode != 0:
                msg = r.stderr.decode("utf-8", "replace").strip().splitlines()
                out[c["id"]] = dict(status="reject", message=(msg[0] if msg else f"exit {r.returncode}")); continue
            parts = r.stdout.split(b"\0"); files = []
            for rec in parts:
                if not rec: continue
                a, d, path = rec.split(b"\t", 2)
                files.append([path.decode("utf-8", "backslashreplace"), a.decode() if a == b"-" else int(a), d.decode() if d == b"-" else int(d)])
            s = run(["--summary"], p, cwd).stdout.decode("utf-8", "replace").splitlines()
            out[c["id"]] = dict(status="ok", files=files, summary=[l.strip() for l in s])
        finally: os.unlink(p)
    os.rmdir(cwd)
    json.dump(out, open(sys.argv[2], "w"), indent=0, ensure_ascii=False, sort_keys=True)
    print("ref:", len(out), file=sys.stderr)
if __name__ == "__main__": main()
