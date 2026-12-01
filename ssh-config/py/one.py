#!/usr/bin/env python3
"""Python adapters, one lookup per call. Usage: one.py paramiko|asyncssh CONFIG HOST -> JSON {status, values} on stdout.
paramiko 5.1.0: SSHConfig.from_path(CONFIG).lookup(HOST).
asyncssh 2.24.2: asyncssh.config.SSHClientConfig.load(None, CONFIG, False, False, False, local_user, (), HOST, ()),
  then .get(<Option>) with asyncssh's option names."""
import getpass, json, sys
KEYS = ["hostname", "user", "port", "identityfile", "proxyjump", "proxycommand", "forwardagent", "compression",
        "identitiesonly", "stricthostkeychecking", "serveraliveinterval", "serveralivecountmax", "connecttimeout",
        "sendenv", "localforward"]
AS = {k: n for k, n in zip(KEYS, ["Hostname", "User", "Port", "IdentityFile", "ProxyJump", "ProxyCommand", "ForwardAgent",
      "Compression", "IdentitiesOnly", "StrictHostKeyChecking", "ServerAliveInterval", "ServerAliveCountMax",
      "ConnectTimeout", "SendEnv", "LocalForward"])}
MULTI = {"identityfile", "sendenv", "localforward"}
def s(v, k=""):
    if v is None: return None
    if isinstance(v, (list, tuple)) and k not in MULTI: return " ".join(map(str, v))
    if isinstance(v, bool): return "yes" if v else "no"
    if isinstance(v, (list, tuple)):
        out = [" ".join(map(str, x)) if isinstance(x, (list, tuple)) else str(x) for x in v]
        return out or None
    return str(v)
def main():
    lib, cfg, host = sys.argv[1:4]
    try:
        if lib == "paramiko":
            import paramiko
            d = paramiko.SSHConfig.from_path(cfg).lookup(host); vals = {k: s(d.get(k), k) for k in KEYS}
        else:
            from asyncssh.config import SSHClientConfig
            c = SSHClientConfig.load(None, cfg, False, False, False, getpass.getuser(), (), host, ())
            vals = {k: s(c.get(AS[k]), k) for k in KEYS}
        print(json.dumps(dict(status="ok", values=vals)))
    except Exception as e:
        print(json.dumps(dict(status=f"ERR: {type(e).__name__}: {str(e)[:150]}", values={})))
if __name__ == "__main__": main()
