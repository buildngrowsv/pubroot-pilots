#!/usr/bin/env python3
"""Compare library outputs with the git reference. Usage: analyze.py cases.json ref.json rawdir outprefix [hide]
Verdicts: A agree (same entries in the same order, same stage, and same skip-worktree / intent-to-add bits where the
library reports them); Ao same entries in a different order; D entries differ; S entries agree but a stage or flag differs;
V library rejects an index git reads; F library reads an index git rejects; R both reject; C crash.
With 'hide' (real-world), paths are replaced by a hash prefix in the report."""
import json, sys, hashlib
cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); raw = sys.argv[3]; pre = sys.argv[4]
hide = len(sys.argv) > 5 and sys.argv[5] == "hide"
LIBS = json.load(open(f"{raw}/libs.json"))
data = {lib: json.load(open(f"{raw}/lib{i}.json")) for i, lib in enumerate(LIBS)}

def keyf(path):
    for k in (path, path.replace("/", "_")):
        pass
    return path

def lookup(d, cid):
    for k, v in d.items():
        base = k.replace("\\", "/").split("/")[-1]
        if base == cid + ".idx": return v
    raise KeyError(cid)

def shown(e):
    p = bytes.fromhex(e["path"])
    if hide: return "#" + hashlib.sha256(p).hexdigest()[:10]
    return repr(p)[2:-1] if not p.isascii() or any(c < 32 for c in p) else p.decode()

def tup(e, stage=True):
    return (e["path"], e["mode"], e["oid"], e["stage"] if stage else None)

def compare(r, x, lib):
    if x["status"] == "crash": return "C", x.get("error", "")
    if r["status"] == "error" and x["status"] == "error": return "R", ""
    if r["status"] == "error": return "F", f"library lists {len(x['entries'])} entries"
    if x["status"] == "error": return "V", x.get("error", "")[:120]
    re_, xe = r["entries"], x["entries"]
    has_stage = not any(e["stage"] is None for e in xe)
    a = [tup(e, has_stage) for e in re_]; b = [tup(e, has_stage) for e in xe]
    if a != b:
        if sorted(map(str, a)) == sorted(map(str, b)): return "Ao", "same entries, different order"
        sa, sb = set(map(str, a)), set(map(str, b))
        miss = [shown(e) for e, t in zip(re_, a) if str(t) not in sb]; extra = [shown(e) for e, t in zip(xe, b) if str(t) not in sa]
        return "D", ("missing: " + ", ".join(miss[:4]) if miss else "") + ("; " if miss and extra else "") + ("extra/different: " + ", ".join(extra[:4]) if extra else "")
    # flags
    notes = []
    for er, ex in zip(re_, xe):
        f = int(er["flags"] or "0", 16)
        for bit, name, fld in ((0x40000000, "skip-worktree", "skip"), (0x20000000, "intent-to-add", "ita")):
            if ex.get(fld) is None: continue
            if bool(f & bit) != bool(ex[fld]): notes.append(f"{shown(er)}: {name} git={bool(f & bit)} lib={bool(ex[fld])}")
    if notes: return "S", "; ".join(notes[:3])
    return "A", ""

V = {}; W = {}
for c in cases:
    for lib in LIBS:
        v, why = compare(ref[c["id"]], lookup(data[lib], c["id"]), lib)
        V[(c["id"], lib)] = v; W[(c["id"], lib)] = why
short = {lib: f"L{i+1}" for i, lib in enumerate(LIBS)}
lines = []
lines.append("Libraries: " + "; ".join(f"{short[l]} = {l}" for l in LIBS))
lines.append("Verdicts: A agree, Ao same entries different order, D entries differ, S entries agree but stage/flags differ, V library rejects what git reads, F library reads what git rejects, R both reject, C crash")
lines.append("")
w = max(len(l) for l in LIBS)
hdr = "case  ref  " + " ".join(short[l].ljust(3) for l in LIBS) + "  description"
lines.append(hdr)
for c in cases:
    lines.append(f"{c['id']:<5} {'ok ' if ref[c['id']]['status']=='ok' else 'err'}  " + " ".join(V[(c['id'], l)].ljust(3) for l in LIBS) + "  " + ("" if hide else c["desc"]))
lines.append("")
lines.append("Summary (counts per verdict)")
lines.append("library".ljust(w) + "  " + "  ".join(k.rjust(3) for k in ["A", "Ao", "D", "S", "V", "F", "R", "C"]) + "   agree/total")
summ = {}
for lib in LIBS:
    cnt = {k: sum(1 for c in cases if V[(c["id"], lib)] == k) for k in ["A", "Ao", "D", "S", "V", "F", "R", "C"]}
    summ[lib] = cnt
    lines.append(lib.ljust(w) + "  " + "  ".join(str(cnt[k]).rjust(3) for k in ["A", "Ao", "D", "S", "V", "F", "R", "C"]) + f"   {cnt['A']}/{len(cases)}")
open(pre + ".report.txt", "w").write("\n".join(lines) + "\n")
wl = []
for c in cases:
    for lib in LIBS:
        if V[(c["id"], lib)] != "A" and W[(c["id"], lib)]:
            wl.append(f"{c['id']} {lib}: {V[(c['id'], lib)]} {W[(c['id'], lib)]}")
open(pre + ".why.txt", "w").write("\n".join(wl) + "\n")
json.dump(dict(libs=LIBS, summary=summ, verdicts={f"{k[0]}|{k[1]}": v for k, v in V.items()}), open(pre + ".summary.json", "w"), indent=1, sort_keys=True)
print("\n".join(lines[-len(LIBS)-2:]))
