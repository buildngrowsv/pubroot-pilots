#!/usr/bin/env python3
"""Run every adapter on every case file. Usage: libs.py cases.json ref.json out.json
Adapters print {status, cmd}. identify, file-identify and shebang-command report a command (program and arguments);
mvdan-sh and go-enry report a name (shell name, language list) and are also asked for their answer on the canonical
line "#!/usr/bin/P" for the program P that actually ran (stored as canon; [] when nothing ran)."""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import write_case
PY = os.environ.get("SB_PY", sys.executable)
TIMEOUT = 20
LIBS = {
    "identify (Python)": [PY, f"{HERE}/py/one.py"],
    "file-identify (Rust)": [f"{HERE}/rs/target/release/sb_rs"],
    "shebang-command (npm)": ["node", f"{HERE}/js/one.mjs"],
    "mvdan.cc/sh fileutil (Go)": [f"{HERE}/.bin-go", "mvdan-sh"],
    "go-enry (Go)": [f"{HERE}/.bin-go", "go-enry"],
}
NAMED = {"mvdan.cc/sh fileutil (Go)": "mvdan-sh", "go-enry (Go)": "go-enry"}
def call(cmd):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG"))}; env.update(LC_ALL="C.UTF-8", TZ="UTC")
    try: p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT, env=env, errors="replace")
    except subprocess.TimeoutExpired: return dict(status=f"HANG (killed after {TIMEOUT} s)", cmd=[])
    try: return json.loads(p.stdout.strip().split("\n")[-1])
    except Exception: return dict(status=f"CRASH rc={p.returncode}", cmd=[])
def one(path, lib, prog):
    r = call(LIBS[lib] + [path]); r["status"] = r["status"].replace(path, "<file>")
    if lib in NAMED: r["canon"] = call([f"{HERE}/.bin-go", "-canon", NAMED[lib], prog])["cmd"] if prog else []
    return r
def main():
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); d = tempfile.mkdtemp(prefix="sblib-")
    files = {c["id"]: write_case(d, c) for c in cases}
    jobs = [(c["id"], lib) for c in cases for lib in LIBS]
    prog = lambda cid: ref[cid].get("program") if ref[cid]["status"] == "ok" else None
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(lambda j: one(files[j[0]], j[1], prog(j[0])), jobs))
    res = {}
    for (cid, lib), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    shutil.rmtree(d)
    json.dump(res, open(sys.argv[3], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
