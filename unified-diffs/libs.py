#!/usr/bin/env python3
"""Run every adapter on every case file. Usage: libs.py cases.json out.json
Adapters print {status, files: [[old, new, added, deleted, binary]], message?}. A run is killed after 20 s (HANG)."""
import json, os, subprocess, sys, tempfile, shutil, base64
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("UD_PY", sys.executable)
TIMEOUT = 20
LIBS = {
    "unidiff (Python)": [PY, f"{HERE}/py/one.py", "unidiff"],
    "whatthepatch (Python)": [PY, f"{HERE}/py/one.py", "whatthepatch"],
    "parse-diff (npm)": ["node", f"{HERE}/js/one.mjs", "parse-diff"],
    "jsdiff (npm diff)": ["node", f"{HERE}/js/one.mjs", "jsdiff"],
    "go-gitdiff (Go)": [f"{HERE}/.bin-go", "go-gitdiff"],
    "sourcegraph go-diff (Go)": [f"{HERE}/.bin-go", "go-diff"],
    "patch (Rust)": [f"{HERE}/rs/target/release/ud_rs", "patch"],
    "unidiff (Rust)": [f"{HERE}/rs/target/release/ud_rs", "unidiff"],
}
def call(cmd):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG"))}; env.update(LC_ALL="C.UTF-8", TZ="UTC")
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, env=env, errors="replace")
    except subprocess.TimeoutExpired: return dict(status="HANG", message=f"killed after {TIMEOUT} s", files=[])
    try: return json.loads(p.stdout.strip().split("\n")[-1])
    except Exception: return dict(status="CRASH", message=f"rc={p.returncode} " + p.stderr.strip()[-200:], files=[])
def main():
    cases = json.load(open(sys.argv[1])); d = tempfile.mkdtemp(prefix="udlib-"); files = {}
    for c in cases:
        if "path" in c: files[c["id"]] = c["path"]
        else:
            p = os.path.join(d, c["id"] + ".patch"); open(p, "wb").write(base64.b64decode(c["b64"])); files[c["id"]] = p
    jobs = [(c["id"], lib) for c in cases for lib in LIBS]
    def one(j):
        r = call(LIBS[j[1]] + [files[j[0]]])
        if "message" in r: r["message"] = r["message"].replace(files[j[0]], "<file>")
        return r
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(one, jobs))
    res = {}
    for (cid, lib), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    shutil.rmtree(d)
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
