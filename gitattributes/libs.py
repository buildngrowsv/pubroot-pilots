#!/usr/bin/env python3
"""Run every adapter on every case repository. Usage: libs.py cases.json out.json
Each adapter gets the repository directory and {"paths", "names"} on stdin and prints {status, results}; results map
path -> {attr: "set"|"unset"|"value:<v>"} with unspecified attributes omitted, or {"__error__": msg} for a per-path failure."""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import build_repo, iso_env, names_in
PY = os.environ.get("GA_PY", sys.executable)
LIBS = {
    "dulwich": [PY, f"{HERE}/py/one.py", "dulwich"],
    "pygit2": [PY, f"{HERE}/py/one.py", "pygit2"],
    "go-git": [f"{HERE}/.bin-go"],
    "gix-attributes": [f"{HERE}/rs/target/release/ga_rs"],
    "git-attributes (npm)": ["node", f"{HERE}/js/one.mjs"],
}
def one(root, repo, lib, paths, names):
    p = subprocess.run(LIBS[lib] + [repo], input=json.dumps(dict(paths=paths, names=names)), capture_output=True, text=True,
                       env=iso_env(root), timeout=300)
    try: r = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception: return dict(status=f"CRASH rc={p.returncode}: {p.stderr.strip()[-160:]}", results={})
    r["status"] = r["status"].replace(repo, "<repo>")
    return r
def run_cases(cases, root):
    repos = {c["id"]: build_repo(root, c) for c in cases}
    jobs = [(c["id"], lib) for c in cases for lib in LIBS]
    byid = {c["id"]: c for c in cases}
    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(lambda j: one(root, repos[j[0]], j[1], byid[j[0]]["paths"], names_in(byid[j[0]])), jobs))
    res = {}
    for (cid, lib), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    return res
def main():
    cases = json.load(open(sys.argv[1])); root = tempfile.mkdtemp(prefix="galib-")
    res = run_cases(cases, root); shutil.rmtree(root)
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
