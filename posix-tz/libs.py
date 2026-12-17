#!/usr/bin/env python3
"""Run every adapter on every case at the reference's instants. Usage: libs.py cases.json ref.json outdir
Writes outdir/<lib>.json (large; run_all.sh deletes them after analysis)."""
import json, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.environ.get("TZ_PY", sys.executable)
LIBS = {
    "python-dateutil tzstr": [PY, f"{HERE}/py/one.py", "dateutil"],
    "zoneinfo (CPython, C)": [PY, f"{HERE}/py/one.py", "zoneinfo-c"],
    "zoneinfo (CPython, pure Python)": [PY, f"{HERE}/py/one.py", "zoneinfo-py"],
    "Go time": [f"{HERE}/.bin-go"],
    "tz-rs (TZif v3)": [f"{HERE}/rs/target/release/tz_rs_adapter", "tz-rs-tzif"],
    "tz-rs strict (from_posix_tz)": [f"{HERE}/rs/target/release/tz_rs_adapter", "tz-rs"],
    "jiff": [f"{HERE}/rs/target/release/tz_rs_adapter", "jiff"],
}
def main():
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); out = sys.argv[3]; os.makedirs(out, exist_ok=True)
    job = os.path.join(out, "job.json")
    json.dump([dict(id=c["id"], tz=c["tz"], inst=ref[c["id"]]["inst"]) for c in cases], open(job, "w"))
    env = {k: v for k, v in os.environ.items() if k not in ("TZ",)}; env.update(TZ="UTC", LC_ALL="C.UTF-8")
    for i, (lib, cmd) in enumerate(LIBS.items()):
        subprocess.run(cmd + [job, os.path.join(out, f"lib{i}.json")], check=True, env=env, timeout=1800)
    json.dump(list(LIBS), open(os.path.join(out, "libs.json"), "w"))
if __name__ == "__main__": main()
