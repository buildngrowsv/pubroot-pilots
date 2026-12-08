#!/usr/bin/env python3
"""Reference: `git check-attr -a -z --stdin` (git 2.47.3) in each case repository, with system, global and XDG attribute
files disabled. Usage: ref.py cases.json out.json. Output per case: {paths: {path: {attr: "set"|"unset"|"value:<v>"}},
warnings: [...]}; unspecified attributes are omitted (check-attr -a prints only specified ones)."""
import json, os, subprocess, sys, tempfile, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import build_repo, iso_env
def run(root, case):
    d = build_repo(root, case)
    p = subprocess.run(["git", "-c", "core.attributesFile=/dev/null", "check-attr", "-a", "-z", "--stdin"], cwd=d,
                       input=("\0".join(case["paths"]) + "\0").encode(), capture_output=True, env=iso_env(root))
    out = {q: {} for q in case["paths"]}
    f = p.stdout.decode("utf-8", "surrogateescape").split("\0")
    for i in range(0, len(f) - 2, 3):
        path, attr, info = f[i], f[i + 1], f[i + 2]
        out.setdefault(path, {})[attr] = info if info in ("set", "unset") else "value:" + info
    warn = [w.replace(d, "<repo>") for w in p.stderr.decode("utf-8", "replace").splitlines() if w.strip()]
    return dict(rc=p.returncode, paths=out, warnings=warn)
def main():
    cases = json.load(open(sys.argv[1])); root = tempfile.mkdtemp(prefix="garef-")
    res = {c["id"]: run(root, c) for c in cases}
    shutil.rmtree(root)
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"ref: {len(cases)} cases", file=sys.stderr)
if __name__ == "__main__": main()
