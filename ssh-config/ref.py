#!/usr/bin/env python3
"""Reference: `ssh -G -F ~/.ssh/config <host>` (OpenSSH 10.0p2) per case. Usage: ref.py cases.json out.json
OpenSSH resolves ~ and relative Include paths against the passwd home directory, not $HOME, so each case runs in a
user+mount+network namespace (`unshare -rmn`; no network, so CanonicalizeHostname lookups fail the same way every run) where the case's sandbox home is bind-mounted on /root (uid 0 inside the
namespace is the invoking user outside). A baseline run with `-F /dev/null` gives OpenSSH's defaults for the host.
Local user names are replaced by <local>."""
import json, os, subprocess, sys, tempfile, getpass
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import KEYS, MULTI, sandbox, norm
def run_g(home, host, cfg):
    sh = f'mount --bind "{home}" /root && HOME=/root exec ssh -G -F {cfg} -- "$0"'
    p = subprocess.run(["unshare", "-rmn", "sh", "-c", sh, host], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if p.returncode != 0:
        msg = [l for l in p.stderr.splitlines() if "Pseudo-terminal" not in l]
        return None, (msg[0] if msg else f"rc {p.returncode}")
    vals = {}
    for line in p.stdout.splitlines():
        k, _, v = line.partition(" ")
        if k in KEYS: vals.setdefault(k, []).append(v)
    return {k: (v if k in MULTI else v[0]) for k, v in vals.items()}, None
def main():
    cases = json.load(open(sys.argv[1])); root = tempfile.mkdtemp(prefix="sshref-"); res = {}
    for c in cases:
        home = sandbox(root, c)
        vals, err = run_g(home, c["host"], "/root/.ssh/config")
        base, berr = run_g(home, c["host"], "/dev/null")
        def clean(d):
            d = {k: norm(k, v) for k, v in (d or {}).items()}
            if d.get("user") in ("root", getpass.getuser()): d["user"] = "<local>"
            return d
        res[c["id"]] = dict(status="ok" if err is None else f"ERR: {err.replace(root, '<sandbox>')}", values=clean(vals), baseline=clean(base))
    subprocess.run(["rm", "-rf", root])
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True)
    print(f"ref: {len(res)} cases", file=sys.stderr)
if __name__ == "__main__": main()
