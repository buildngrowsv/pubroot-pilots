#!/usr/bin/env python3
"""Reference relations from the native tools. Usage: ref.py cases.json out.json
deb: dpkg --compare-versions (lt, eq); a dpkg 'error' is ERR, a 'warning' is kept with the lenient result (warn=True).
rpm: rpm's Lua API, rpm.ver(a) compared with rpm.ver(b) (rpmverCmp on epoch, version, release); nil -> ERR.
apk: apk.static version -t a b (apk-tools 2.14.13); validity flags from apk version -c."""
import json, os, subprocess, sys, tempfile
APK = os.environ.get("APK", "apk.static")
def deb(a, b):
    out = {}
    for op in ("lt", "eq"):
        p = subprocess.run(["dpkg", "--compare-versions", "--", a, op, b], capture_output=True, text=True)
        if p.returncode not in (0, 1) or "error" in p.stderr: return dict(rel="ERR", msg=p.stderr.strip().splitlines()[0] if p.stderr.strip() else f"rc {p.returncode}")
        out[op] = p.returncode == 0; out.setdefault("warn", False); out["warn"] |= "warning" in p.stderr
    return dict(rel="<" if out["lt"] else "=" if out["eq"] else ">", warn=out["warn"])
LUA = r'''%{lua:
for line in io.lines(os.getenv("RPMPAIRS")) do
  local id, a, b = line:match("^([^\t]*)\t([^\t]*)\t([^\t]*)$")
  local va, vb = rpm.ver(a), rpm.ver(b)
  local r
  if va == nil or vb == nil then r = "ERR" elseif va < vb then r = "<" elseif va == vb then r = "=" else r = ">" end
  print(id .. "\t" .. r .. "\n")
end}'''
def rpm_batch(pairs):
    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".tsv") as f:
        for i, a, b in pairs: f.write(f"{i}\t{a}\t{b}\n")
    p = subprocess.run(["rpm", "--eval", LUA], capture_output=True, text=True, env=dict(os.environ, RPMPAIRS=f.name))
    os.unlink(f.name)
    res = {}
    for line in p.stdout.splitlines():
        if "\t" in line: i, r = line.split("\t"); res[i] = dict(rel=r)
    return res
def apk(a, b):
    p = subprocess.run([APK, "version", "-t", a, b], capture_output=True, text=True)
    r = p.stdout.strip()
    v = [subprocess.run([APK, "version", "-c", x], capture_output=True, text=True).returncode == 0 for x in (a, b)]
    return dict(rel=r if r in ("<", "=", ">") else "ERR", valid=v)
def main():
    cases = json.load(open(sys.argv[1])); res = {}
    rp = [(c["id"], c["a"], c["b"]) for c in cases if c["fam"] == "rpm"]
    if rp:
        # rpm.ver cannot see a tab or newline; no case contains one
        res.update(rpm_batch(rp))
    for c in cases:
        if c["fam"] == "deb": res[c["id"]] = deb(c["a"], c["b"])
        elif c["fam"] == "apk": res[c["id"]] = apk(c["a"], c["b"])
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True)
    print(f"ref: {len(res)} relations", file=sys.stderr)
if __name__ == "__main__": main()
