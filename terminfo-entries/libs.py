#!/usr/bin/env python3
"""Run every adapter on every case. Usage: libs.py cases.json ref.json out.json
Adapters print {status, names, bools, nums, strs}. terminfo (Rust), termini (Rust) and Gotty (Go) cannot list what
they parsed, so they are asked for every standard capability name plus the extended names the reference found."""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import write_tree
CAPS = f"{HERE}/caps.json"; RS = f"{HERE}/rs/target/release/ti_rs"; GO = f"{HERE}/.bin-go"
TIMEOUT = 20
LIBS = {
    "term (Rust)": [RS, "term"], "terminfo (Rust)": [RS, "terminfo"], "termini (Rust)": [RS, "termini"],
    "terminfo-lean (Rust)": [RS, "terminfo-lean"], "xo/terminfo (Go)": [GO, "xo"], "Gotty (Go)": [GO, "gotty"],
    "blessed (npm)": ["node", f"{HERE}/js/one.mjs"],
}
def call(lib, path, ext):
    cmd = LIBS[lib] + [path, CAPS] + ([",".join(ext)] if lib != "blessed (npm)" else [])
    env = {k: v for k, v in os.environ.items() if k not in ("TERMINFO", "TERMINFO_DIRS", "TERM")}; env.update(LC_ALL="C.UTF-8")
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, env=env, errors="replace")
    except subprocess.TimeoutExpired: return dict(status=f"HANG (killed after {TIMEOUT} s)")
    try: r = json.loads(p.stdout.strip().split("\n")[-1])
    except Exception: return dict(status=f"CRASH rc={p.returncode}")
    r["status"] = r["status"].replace(path, "<file>"); return r
def main():
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); d = tempfile.mkdtemp(prefix="tilib-")
    files = write_tree(d, cases)
    jobs = [(c["id"], lib) for c in cases for lib in LIBS]
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(lambda j: call(j[1], files[j[0]], ref[j[0]].get("ext", [])), jobs))
    res = {}
    for (cid, lib), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    shutil.rmtree(d)
    json.dump(res, open(sys.argv[3], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
