#!/usr/bin/env python3
"""Compare library outputs with GNU ar. Usage: analyze.py cases.json ref.json rawdir outprefix [hide]
Reference entry = one line of `ar tvO`; reference rejects when that listing exits non-zero.
Library entry normalisation: one trailing '/' is stripped from a library name longer than one character (unix-ar and
the Go readers keep the '/' that terminates short names in the header).
Compared fields: name, size, permission bits (mode & 0o7777), uid, gid, and content sha256, each where the library reports it.
Verdicts: A agree; Ao same entries in another order; D entries differ; V library rejects or fails on an archive ar lists;
F library lists an archive ar rejects; R both reject; C crash, hang or no output."""
import json, sys, hashlib
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); raw = sys.argv[3]; pre = sys.argv[4]
hide = len(sys.argv) > 5 and sys.argv[5] == "hide"
LIBS = json.load(open(f"{raw}/libs.json"))
data = {lib: json.load(open(f"{raw}/lib{i}.json")) for i, lib in enumerate(LIBS)}
def lookup(d, cid):
    for k, v in d.items():
        b = k.replace("\\", "/").split("/")[-1]
        if b in (cid + ".a", cid + ".deb"): return v
    return dict(status="crash", error="no output", entries=[])
def shown(h):
    p = bytes.fromhex(h) if h is not None else b""
    if hide: return "#" + hashlib.sha256(p).hexdigest()[:10]
    return repr(p)[2:-1] if (not p.isascii() or any(c < 32 for c in p)) else p.decode()
def PERM(ms):
    ms = ms.ljust(9, "-")
    v = 0
    for i, ch in enumerate(ms[0:9]):
        if ch not in "-sStT": v |= 1 << (8 - i)
    if ms[2] in "sS": v |= 0o4000
    if ms[5] in "sS": v |= 0o2000
    if ms[8] in "tT": v |= 0o1000
    return v
def ref_entries(r):
    return [dict(name=e["name"], perm=PERM(e["mode"]), uid=e["uid"], gid=e["gid"], size=e["size"], sha=e["sha256"]) for e in r["entries"]]
def lib_entries(x):
    out = []
    for e in x["entries"]:
        nm = bytes.fromhex(e["name"])
        if len(nm) > 1 and nm.endswith(b"/"): nm = nm[:-1]
        m = e.get("mode")
        out.append(dict(name=nm.hex(), perm=(m & 0o7777) if m is not None else None, uid=e.get("uid"), gid=e.get("gid"), size=e.get("size"), sha=e.get("sha256")))
    return out
def same(a, b):
    if a["name"] != b["name"]: return "name"
    if b["size"] is not None and a["size"] != b["size"]: return "size"
    if b["perm"] is not None and a["perm"] != b["perm"]: return "perm"
    if b["uid"] is not None and a["uid"] != b["uid"]: return "uid"
    if b["gid"] is not None and a["gid"] != b["gid"]: return "gid"
    if a["sha"] and b["sha"] and a["sha"] != b["sha"]: return "content"
    return None
def key(e): return (e["name"], e["size"])
def verdict(r, x):
    rok = r["status"] == "ok"; lst = x["status"]
    if lst == "crash": return "C", ""
    lok = lst == "ok"
    if not rok and not lok: return "R", ""
    if rok and not lok: return "V", x.get("error", "")[:100]
    if not rok and lok: return "F", "lib=[" + ", ".join(shown(e["name"]) for e in lib_entries(x)) + "]"
    R = ref_entries(r); L = lib_entries(x)
    if R and not L: return "V", "library returned no entries and no error"
    if len(R) == len(L) and all(same(a, b) is None for a, b in zip(R, L)): return "A", ""
    if len(R) == len(L) and sorted(map(key, R)) == sorted(map(key, L)) and sorted(R, key=key) and all(same(a, b) is None for a, b in zip(sorted(R, key=key), sorted(L, key=key))): return "Ao", ""
    why = "ref=[" + ", ".join(shown(e["name"]) for e in R) + "] lib=[" + ", ".join(shown(e["name"]) for e in L) + "]"
    if len(R) == len(L):
        for a, b in zip(R, L):
            d = same(a, b)
            if d: why = d + " " + why; break
    return "D", why
lines = []; counts = {lib: {} for lib in LIBS}; whys = []
lines.append("Libraries: " + "; ".join(f"L{i+1} = {l}" for i, l in enumerate(LIBS)))
lines.append("Verdicts: A agree, Ao same entries different order, D entries differ, V library fails on an archive ar lists, F library lists an archive ar rejects, R both reject, C crash/hang/no output")
lines.append("")
lines.append("case  ref  " + "  ".join(f"L{i+1}" for i in range(len(LIBS))) + "   description")
for c in cases:
    cid = c["id"]; r = ref[cid]
    row = []
    for lib in LIBS:
        v, why = verdict(r, lookup(data[lib], cid))
        counts[lib][v] = counts[lib].get(v, 0) + 1
        row.append(v)
        if why and v in ("D", "V", "F"): whys.append(f"{cid} {lib} {v}: {why}")
    lines.append(f"{cid:5s} {'ok ' if r['status']=='ok' else 'err'}  " + "  ".join(f"{v:2s}" for v in row) + "   " + c["desc"])
lines.append("")
for lib in LIBS:
    lines.append(f"{lib}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts[lib].items())))
open(pre + ".report.txt", "w").write("\n".join(lines) + "\n")
open(pre + ".why.txt", "w").write("\n".join(whys) + "\n")
json.dump(counts, open(pre + ".summary.json", "w"), indent=1, sort_keys=True)
