#!/usr/bin/env python3
"""Run every library adapter on every case. Usage: libs.py cases.json out.json
Each lookup runs as its own process in the same sandbox as the reference: a user+mount+network namespace (no network) with the case's home
bind-mounted on /root and HOME=/root, so ~, relative Include paths and home-directory lookups (passwd or $HOME) resolve
the same way for OpenSSH and for every library. Adapters print {status, values}; values are normalised with common.norm."""
import json, os, subprocess, sys, tempfile, getpass
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import KEYS, sandbox, norm
PY = os.environ.get("SSHCFG_PY", sys.executable)
JCP = f"{HERE}/java/build:{HERE}/java/lib/jsch-2.28.8.jar"
LIBS = {
    "paramiko": [PY, f"{HERE}/py/one.py", "paramiko"],
    "asyncssh": [PY, f"{HERE}/py/one.py", "asyncssh"],
    "kevinburke/ssh_config": [f"{HERE}/.bin-go"],
    "ssh-config (npm)": ["node", f"{HERE}/js/one.mjs"],
    "ssh2-config": [f"{HERE}/rs/target/release/ssh_config_rs"],
    "jsch": ["java", "-Xshare:auto", "-XX:TieredStopAtLevel=1", "-cp", JCP, "One"],
}
LOCAL = {"root", getpass.getuser()}
def one(home, lib, host):
    cmd = " ".join(f"'{a}'" for a in LIBS[lib])
    sh = f'mount --bind "{home}" /root && cd / && HOME=/root exec {cmd} /root/.ssh/config "$0"'
    p = subprocess.run(["unshare", "-rmn", "sh", "-c", sh, host], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=120)
    try: r = json.loads(p.stdout.strip().splitlines()[-1])
    except Exception: return dict(status=f"CRASH rc={p.returncode}", values={})
    vals = {}
    for k in KEYS:
        v = norm(k, r.get("values", {}).get(k), home="/root")
        if k == "user" and v in LOCAL: v = "<local>"
        vals[k] = v
    st = r["status"]
    if st != "ok": st = st.replace(home, "<sandbox>").replace("/root", "~")[:160]
    return dict(status=st, values=vals if st == "ok" else {})
def main():
    cases = json.load(open(sys.argv[1])); root = tempfile.mkdtemp(prefix="sshlib-")
    homes = {c["id"]: sandbox(root, c) for c in cases}
    jobs = [(c["id"], lib, c["host"]) for c in cases for lib in LIBS]
    with ThreadPoolExecutor(8) as ex:
        outs = list(ex.map(lambda j: one(homes[j[0]], j[1], j[2]), jobs))
    res = {}
    for (cid, lib, _), o in zip(jobs, outs): res.setdefault(cid, {})[lib] = o
    subprocess.run(["rm", "-rf", root])
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True)
    print(f"libs: {len(cases)} cases x {len(LIBS)} libraries", file=sys.stderr)
if __name__ == "__main__": main()
