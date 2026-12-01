"""Shared helpers: sandbox layout, probed keys and value normalisation (used by ref.py, py/run.py and analyze.py)."""
import json, os, shutil
KEYS = ["hostname", "user", "port", "identityfile", "proxyjump", "proxycommand", "forwardagent", "compression",
        "identitiesonly", "stricthostkeychecking", "serveraliveinterval", "serveralivecountmax", "connecttimeout",
        "sendenv", "localforward"]
MULTI = {"identityfile", "sendenv", "localforward"}
LOWER = {"hostname", "forwardagent", "compression", "identitiesonly", "stricthostkeychecking"}
def sandbox(root, case):
    """Create ROOT/<id>/home with .ssh/config and the case's extra files; return the HOME path."""
    home = os.path.join(root, case["id"], "home")
    shutil.rmtree(os.path.dirname(home), ignore_errors=True)
    os.makedirs(os.path.join(home, ".ssh"))
    with open(os.path.join(home, ".ssh", "config"), "w", newline="") as f: f.write(case["config"])
    for rel, text in case["files"].items():
        p = os.path.join(home, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", newline="") as f: f.write(text)
    return home
def norm(key, v, home=None):
    """Normalise one value: None stays None; lists are flattened on whitespace for sendenv; the sandbox home becomes ~; brackets
    around LocalForward hosts are dropped (ssh -G prints [localhost]:80 for localhost:80)."""
    if v is None: return None
    vals = v if isinstance(v, list) else [v]
    out = []
    for x in vals:
        x = str(x)
        if home: x = x.replace(home, "~")
        x = x.replace("/root/", "~/") if x.startswith("/root/") else x
        x = " ".join(x.split())
        if key in LOWER: x = x.lower()
        if key == "localforward": x = x.replace("[", "").replace("]", "")
        if key == "sendenv": out.extend(x.split())
        else: out.append(x)
    if key in MULTI: return out
    return out[0] if out else None
