#!/usr/bin/env python3
"""Run every adapter on every case file. Usage: libs.py cases.json out.json
Adapters print {status, values[, unsupported]}."""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import write_case
PY = os.environ.get("DE_PY", sys.executable)
LIBS = {
    "pyxdg": [PY, f"{HERE}/py/one.py", "pyxdg"],
    "desktop-entry-lib": [PY, f"{HERE}/py/one.py", "desktop-entry-lib"],
    "freedesktop-desktop-entry (Rust)": [f"{HERE}/rs/target/release/de_rs"],
    "tslocum/desktop (Go)": [f"{HERE}/.bin-go"],
    "desktop-entry-parser (npm)": ["node", f"{HERE}/js/one.mjs"],
}
def one(path, lib):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG"))}
    env.update(LC_ALL="C.UTF-8", TZ="UTC")
    p = subprocess.run(LIBS[lib] + [path], capture_output=True, text=True, timeout=120, env=env)
    try: r = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception: return dict(status=f"CRASH rc={p.returncode}", values={})
    r["status"] = r["status"].replace(path, "<file>")
    return r
def main():
    cases = json.load(open(sys.argv[1])); d = tempfile.mkdtemp(prefix="delib-")
    files = {c["id"]: write_case(d, c) for c in cases}
    jobs = [(c["id"], lib) for c in cases for lib in LIBS]
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(lambda j: one(files[j[0]], j[1]), jobs))
    res = {}
    for (cid, lib), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    shutil.rmtree(d)
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
