#!/usr/bin/env python3
"""Compare library outputs with GNU cpio. Usage: analyze.py cases.json ref.json rawdir outprefix [hide]
Reference entry = one line of `cpio -itv --numeric-uid-gid`; reference rejects when that listing exits non-zero.
Library entry normalisation: a leading '/' (fs-explorer) and a trailing '/' on directories (archivey) are stripped;
modes without file-type bits take the type from the library's type field.
Verdicts: A agree; Ao same entries in another order; D entries differ (name, type, permission bits, uid, gid, size,
content hash or symlink target); V library rejects or fails on an archive cpio lists; F library lists an archive cpio
rejects; R both reject; C crash, hang or no output."""
import json, sys, hashlib
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); raw = sys.argv[3]; pre = sys.argv[4]
hide = len(sys.argv) > 5 and sys.argv[5] == "hide"
LIBS = json.load(open(f"{raw}/libs.json"))
data = {lib: json.load(open(f"{raw}/lib{i}.json")) for i, lib in enumerate(LIBS)}
TYPES = {"-": "f", "d": "d", "l": "l", "c": "c", "b": "b", "p": "p", "s": "s"}
LT = {"hardlink": "f", "other": "o", "file": "f", "directory": "d", "dir": "d", "symlink": "l", "fifo": "p", "char": "c", "character": "c",
      "block": "b", "socket": "s", "chardevice": "c", "blockdevice": "b"}
PERM = {c: i for i, c in enumerate("")}
def perm_of(ms):
    v = 0
    for i, ch in enumerate(ms[1:10]):
        if ch not in "-ST": v |= 1 << (8 - i)
    if ms[3] in "sS": v |= 0o4000
    if ms[6] in "sS": v |= 0o2000
    if ms[9] in "tT": v |= 0o1000
    return v
def lookup(d, cid):
    for k, v in d.items():
        if k.replace("\\", "/").split("/")[-1] == cid + ".cpio": return v
    return dict(status="crash", error="no output", entries=[])
def shown(h):
    p = bytes.fromhex(h) if h is not None else b""
    if hide: return "#" + hashlib.sha256(p).hexdigest()[:10]
    return repr(p)[2:-1] if (not p.isascii() or any(c < 32 for c in p)) else p.decode()
def ref_entries(cid, r):
    out = []
    ext = r["extracted"]
    for e in r["entries"]:
        t = TYPES.get(e["mode"][0], "?")
        name = e["name"]
        sha = None
        dup = sum(1 for q in r["entries"] if q["name"] == name) > 1
        if t == "f" and not dup:
            x = ext.get(name)
            if x and x["type"] == "f": sha = x.get("sha256")
        out.append(dict(name=name, type=t, perm=perm_of(e["mode"]), uid=e["uid"], gid=e["gid"], size=e["size"],
                        link=e["link"], sha=sha))
    return out
def lib_entries(x, lib):
    out = []
    for e in x["entries"]:
        nm = bytes.fromhex(e["name"])
        if lib.startswith("fs-explorer") and nm.startswith(b"/"): nm = nm[1:] or b"."
        mode = e.get("mode")
        t = None
        if mode is not None and (mode & 0o170000):
            t = {0o100000: "f", 0o040000: "d", 0o120000: "l", 0o010000: "p", 0o020000: "c", 0o060000: "b", 0o140000: "s"}.get(mode & 0o170000, "?")
        elif e.get("type"):
            t = LT.get(str(e["type"]).lower(), "?")
        if t == "d" and nm.endswith(b"/") and len(nm) > 1: nm = nm[:-1]
        perm = (mode & 0o7777) if mode is not None else None
        out.append(dict(name=nm.hex(), type=t, perm=perm, uid=e.get("uid"), gid=e.get("gid"), size=e.get("size"),
                        link=e.get("link"), sha=e.get("sha256")))
    return out
def same(a, b):
    if a["name"] != b["name"]: return "name"
    if b["type"] is not None and a["type"] != b["type"]: return "type"
    if b["perm"] is not None and a["perm"] != b["perm"]: return "perm"
    if b["uid"] is not None and a["uid"] != b["uid"]: return "uid"
    if b["gid"] is not None and a["gid"] != b["gid"]: return "gid"
    if a["type"] == "f" and b["size"] is not None and a["size"].isdigit() and int(a["size"]) != b["size"]: return "size"
    if a["type"] == "l" and b["link"] is not None and a["link"] != b["link"]: return "link"
    if a["type"] == "f" and a["size"].isdigit() and int(a["size"]) > 0 and a["sha"] and b["sha"] and a["sha"] != "unreadable" and a["sha"] != b["sha"]: return "content"
    return None
def key(e): return (e["name"], e["type"], e["perm"], e["size"] if e["type"] == "f" else None)
def verdict(cid, r, x):
    rok = r["status"] == "ok"
    lst = x["status"]
    if lst == "crash": return "C", ""
    lok = lst == "ok"
    if not rok and not lok: return "R", ""
    if rok and not lok: return "V", x.get("error", "")[:80]
    if not rok and lok: return "F", ""
    R = ref_entries(cid, r); L = lib_entries(x, lib)
    if R and not L and x.get("error") is None:
        return "V", "library returned no entries and no error"
    if len(R) == len(L):
        diffs = [same(a, b) for a, b in zip(R, L)]
        if all(d is None for d in diffs): return "A", ""
    if len(R) == len(L) and sorted(map(key, R)) == sorted(map(key, L)): return "Ao", ""
    why = "ref=[" + ", ".join(shown(e["name"]) + ":" + e["type"] for e in R) + "] lib=[" + ", ".join(shown(e["name"]) + ":" + str(e["type"]) for e in L) + "]"
    if len(R) == len(L):
        for a, b in zip(R, L):
            d = same(a, b)
            if d: why = d + " " + why; break
    return "D", why
lines = []; counts = {lib: {} for lib in LIBS}; whys = []
hdr = "Libraries: " + "; ".join(f"L{i+1} = {l}" for i, l in enumerate(LIBS))
lines.append(hdr)
lines.append("Verdicts: A agree, Ao same entries different order, D entries differ, V library fails on an archive cpio lists, F library lists an archive cpio rejects, R both reject, C crash/hang/no output")
lines.append("")
lines.append("case  ref  " + "  ".join(f"L{i+1}" for i in range(len(LIBS))) + "   description")
for c in cases:
    cid = c["id"]; r = ref[cid]
    row = []
    for lib in LIBS:
        v, why = verdict(cid, r, lookup(data[lib], cid))
        counts[lib][v] = counts[lib].get(v, 0) + 1
        row.append(v)
        if why and v in ("D", "V"): whys.append(f"{cid} {lib} {v}: {why}")
    lines.append(f"{cid:5s} {'ok ' if r['status']=='ok' else 'err'}  " + "  ".join(f"{v:2s}" for v in row) + "   " + c["desc"])
lines.append("")
for lib in LIBS:
    lines.append(f"{lib}: " + ", ".join(f"{k} {v}" for k, v in sorted(counts[lib].items())))
open(pre + ".report.txt", "w").write("\n".join(lines) + "\n")
open(pre + ".why.txt", "w").write("\n".join(whys) + "\n")
json.dump(counts, open(pre + ".summary.json", "w"), indent=1, sort_keys=True)
