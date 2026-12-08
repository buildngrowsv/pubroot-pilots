#!/usr/bin/env python3
"""Run every adapter on every case file. Usage: libs.py cases.json out.json
Adapters print {status, entries}; each entry has source, version, distribution, urgency, maintainer and date (or, for
go-debian, timestamp)."""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import write_case
PY = os.environ.get("DC_PY", sys.executable)
LIBS = {
    "python-debian": [PY, f"{HERE}/py/one.py"],
    "go-debian": [f"{HERE}/.bin-go"],
    "debian-changelog (Rust)": [f"{HERE}/rs/target/release/dc_rs"],
    "deb-changelog (npm)": ["node", f"{HERE}/js/one.mjs"],
}
def one(path, lib):
    p = subprocess.run(LIBS[lib] + [path], capture_output=True, text=True, timeout=300, env=dict(os.environ, TZ="UTC"))
    try: r = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception: return dict(status=f"CRASH rc={p.returncode}", entries=[])
    r["status"] = r["status"].replace(path, "<file>")
    return r
def main():
    cases = json.load(open(sys.argv[1])); d = tempfile.mkdtemp(prefix="dclib-")
    files = {c["id"]: write_case(d, c) for c in cases}
    jobs = [(c["id"], lib) for c in cases for lib in LIBS]
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(lambda j: one(files[j[0]], j[1]), jobs))
    res = {}
    for (cid, lib), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    shutil.rmtree(d)
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
