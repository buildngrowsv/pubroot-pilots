#!/usr/bin/env python3
"""Compare each library with the reference. Usage: analyze.py [--no-values] cases.json ref.json libs.json outprefix
Model: names (split on |), true booleans, numbers, strings (bytes). Negative number values (-1 absent, -2 cancelled, any
other negative) count as not present, for the reference and for every library. A library that exposes no names (terminfo-lean) is not
compared on names. Verdicts: agree, differ (with the parts that differ), rejects-valid, accepts-invalid, both-reject,
crash, hang."""
import json, os, sys
from collections import Counter, defaultdict
args = [a for a in sys.argv[1:] if a != "--no-values"]; NOV = "--no-values" in sys.argv
cases = json.load(open(args[0])); ref = json.load(open(args[1])); libs = json.load(open(args[2])); pre = args[3]
CAPS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "caps.json")))
# ncurses capabilities past the SVr4 set (termcap compatibility, e.g. OTbs, OTnl): bool >= 37, num >= 33, str >= 394
OBS = {n for k, lim in (("bool", 37), ("num", 33), ("str", 394)) for n, _ in CAPS[k][lim:]}
def model(r):
    return dict(names=r.get("names"), bools=set(r.get("bools") or []),
                nums={k: v for k, v in (r.get("nums") or {}).items() if v >= 0}, strs=dict(r.get("strs") or {}))
def diff(R, L, ext):
    parts = []; det = []
    if L["names"] is not None and L["names"] != R["names"]:
        parts.append("names"); det.append(f"names ref={R['names']!r} lib={L['names']!r}" if not NOV else "names")
    for part in ("bools", "nums", "strs"):
        a, b = R[part], L[part]
        ka, kb = set(a), set(b)
        miss, extra = ka - kb, kb - ka
        val = [k for k in ka & kb if part != "bools" and a[k] != b[k]]
        for kind, ks in (("missing", miss), ("extra", extra), ("value", val)):
            if not ks: continue
            std = [k for k in ks if k not in ext and k not in OBS]; ob = [k for k in ks if k in OBS and k not in ext]; ex = [k for k in ks if k in ext]
            for lab, kk in (("std", std), ("obs", ob), ("ext", ex)):
                if kk:
                    parts.append(f"{part}-{kind}-{lab}")
                    if NOV:  # names plus a value class only (no values)
                        def cls(k):
                            if part == "bools": return "t"
                            v = b.get(k) if kind != "missing" else a.get(k)
                            if part == "nums": return "65535+" if v in (65534, 65535, 4294967293, 4294967294, 4294967295) or (v or 0) >= 2**31 else ("0" if v == 0 else "n")
                            if part == "strs": return "empty" if v == "" else ("hi" if any(int(v[i:i + 2], 16) >= 128 for i in range(0, len(v), 2)) else "s")
                            return "t"
                        det.append(f"{part} {kind} {lab}: {sorted(kk)[:8]} classes {sorted(set(cls(k) for k in kk))}")
                    else: det.append(f"{part} {kind} {lab}: " + "; ".join(f"{k} ref={a.get(k) if part != 'bools' else (k in a)!r} lib={b.get(k) if part != 'bools' else (k in b)!r}" for k in sorted(kk)[:6]))
    return parts, det
verd = defaultdict(dict); why = []
names = list(next(iter(libs.values())).keys())
for c in cases:
    cid = c["id"]; r = ref[cid]; rok = r["status"] == "ok"
    for lib in names:
        o = libs[cid][lib]; st = o["status"]
        if st.startswith("CRASH"): v = "crash"
        elif st.startswith("HANG"): v = "hang"
        elif st != "ok": v = "both-reject" if not rok else "rejects-valid"
        elif not rok: v = "accepts-invalid"
        else:
            parts, det = diff(model(r), model(o), set(r.get("ext", [])))
            v = "agree" if not parts else "differ"
            if parts: why.append(f"{cid} [{lib}] " + " | ".join(det))
            verd[cid][lib + "#parts"] = parts
        verd[cid][lib] = v
        if v in ("crash", "hang", "rejects-valid", "accepts-invalid"): why.append(f"{cid} [{lib}] {v}: {st[:100]} (ref: {r['status'][:60]})")
summ = {}
for lib in names:
    cnt = Counter(verd[c["id"]][lib] for c in cases); pc = Counter(p for c in cases for p in verd[c["id"]].get(lib + "#parts", []))
    ok_std = sum(1 for c in cases if verd[c["id"]][lib] in ("agree", "both-reject") or (verd[c["id"]][lib] == "differ" and all(p.endswith(("-ext", "-obs")) or p == "names" for p in verd[c["id"]][lib + "#parts"])))
    summ[lib] = dict(counts=dict(cnt), parts=dict(pc), agree_or_both_reject=cnt["agree"] + cnt["both-reject"], agree_svr4_only=ok_std)
json.dump(dict(n=len(cases), ref=dict(Counter("ok" if ref[c["id"]]["status"] == "ok" else "reject" for c in cases)), libs=summ), open(pre + ".summary.json", "w"), indent=1)
with open(pre + ".report.txt", "w") as f:
    f.write(f"{len(cases)} cases; reference ok {sum(ref[c['id']]['status'] == 'ok' for c in cases)}, rejected {sum(ref[c['id']]['status'] != 'ok' for c in cases)}\n")
    for lib in names:
        s = summ[lib]; f.write(f"{lib:22s} agree(+both-reject) {s['agree_or_both_reject']:5d}  SVr4-only {s['agree_svr4_only']:5d}  {json.dumps(s['counts'], sort_keys=True)}\n")
    f.write("\nparts that differ (cases):\n")
    for lib in names: f.write(f"{lib:22s} {json.dumps(summ[lib]['parts'], sort_keys=True)}\n")
    if not NOV:
        f.write("\nverdict matrix (A agree, R both reject, D differ, V rejects valid, I accepts invalid, C crash, H hang):\n")
        code = {"agree": "A", "both-reject": "R", "differ": "D", "rejects-valid": "V", "accepts-invalid": "I", "crash": "C", "hang": "H"}
        f.write("id    ref | " + " ".join(f"{i}" for i in range(1, len(names) + 1)) + "   " + "  ".join(f"{i}={n}" for i, n in enumerate(names, 1)) + "\n")
        for c in cases:
            f.write(f"{c['id']}  {'ok ' if ref[c['id']]['status'] == 'ok' else 'rej'} | " + " ".join(code[verd[c['id']][l]] for l in names) + f"   {c['desc']}\n")
open(pre + ".why.txt", "w").write("\n".join(why) + "\n")
