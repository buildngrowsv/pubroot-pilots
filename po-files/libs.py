#!/usr/bin/env python3
"""Run every adapter on every case file. Usage: libs.py cases.json out.json
Adapters print {status, entries[, unsupported]}: every message with ctx, id, plural, str (list), fuzzy, obsolete."""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import write_case
PY = os.environ.get("PO_PY", sys.executable)
TIMEOUT = 20
LIBS = {
    "polib": [PY, f"{HERE}/py/one.py", "polib"],
    "Babel": [PY, f"{HERE}/py/one.py", "babel"],
    "gettext-parser (npm)": ["node", f"{HERE}/js/one.mjs", "gettext-parser"],
    "pofile (npm)": ["node", f"{HERE}/js/one.mjs", "pofile"],
    "gotext (Go)": [f"{HERE}/.bin-go", "gotext"],
    "gettext-go (Go)": [f"{HERE}/.bin-go", "gettext-go"],
    "polib (Rust)": [f"{HERE}/rs/target/release/po_rs"],
}
def one(path, lib):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("LC_", "LANG"))}
    env.update(LC_ALL="C.UTF-8", TZ="UTC")
    try: p = subprocess.run(LIBS[lib] + [path], capture_output=True, text=True, timeout=TIMEOUT, env=env)
    except subprocess.TimeoutExpired: return dict(status=f"HANG (killed after {TIMEOUT} s)", entries=[])
    try: r = json.loads(p.stdout.strip().split("\n")[-1])
    except Exception: return dict(status=f"CRASH rc={p.returncode}", entries=[])
    r["status"] = r["status"].replace(path, "<file>")
    # the header entry (msgid "" without context) is not compared: libraries keep or regenerate it differently
    r["entries"] = sorted((e for e in r.get("entries", []) if not (e["id"] == "" and e["ctx"] is None and not e["obsolete"])), key=lambda e: json.dumps(e, sort_keys=True, ensure_ascii=False))
    return r
def main():
    cases = json.load(open(sys.argv[1])); d = tempfile.mkdtemp(prefix="polib-")
    files = {c["id"]: write_case(d, c) for c in cases}
    jobs = [(c["id"], lib) for c in cases for lib in LIBS]
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(lambda j: one(files[j[0]], j[1]), jobs))
    res = {}
    for (cid, lib), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    shutil.rmtree(d)
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
