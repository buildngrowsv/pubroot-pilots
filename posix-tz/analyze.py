#!/usr/bin/env python3
"""Compare each library with glibc. Usage: analyze.py [--no-values] cases.json ref.json libdir outprefix
Per case and library: agree (same UTC offset and abbreviation at every instant), differ (with the instants whose
offset, abbreviation or DST flag differ), rejects (the library refuses a string glibc evaluates), crash.
glibc never refuses a TZ string; when it cannot parse one it uses offset 0 for the rest. We call a glibc result a
'fallback' when every instant has offset 0 and no DST and the string is not a well-formed zero-offset string, and
count a library rejection of such a string as 'both-invalid'. The DST flag is reported separately."""
import hashlib, os, json, re, sys
from collections import Counter, defaultdict
args = [a for a in sys.argv[1:] if a != "--no-values"]; NOV = "--no-values" in sys.argv
cases = json.load(open(args[0])); ref = json.load(open(args[1])); D = args[2]; pre = args[3]
names = json.load(open(f"{D}/libs.json")); libs = {n: json.load(open(f"{D}/lib{i}.json")) for i, n in enumerate(names)}
ZERO = re.compile(r"^(<[A-Za-z0-9+-]{3,}>|[A-Za-z]{3,})\+?0{1,2}(:00){0,2}$")
def fallback(c, r): return all(o == 0 and d == 0 for o, d, _ in r["res"]) and not ZERO.match(c["tz"])
YEAR = lambda s: 1970 + int(s // 31556952)
verd = defaultdict(dict); why = []; dstonly = Counter(); yrs = defaultdict(Counter)
for c in cases:
    r = ref[c["id"]]; fb = fallback(c, r)
    for lib in names:
        o = libs[lib][c["id"]]; st = o["status"]
        if st.startswith("CRASH"): v = "crash"
        elif st != "ok": v = "both-invalid" if fb else "rejects"
        else:
            bad = [i for i, (a, b) in enumerate(zip(r["res"], o["res"])) if a[0] != b[0] or a[2] != b[2]]
            dbad = [i for i, (a, b) in enumerate(zip(r["res"], o["res"])) if a[1] != b[1]]
            v = "accepts-fallback" if (fb and bad) else ("agree" if not bad else "differ")
            if not bad and dbad: dstonly[lib] += 1
            if bad or dbad:
                for i in bad: yrs[lib][YEAR(r["inst"][i])] += 0
                ex = []
                for i in (bad or dbad)[:3]:
                    a, b = r["res"][i], o["res"][i]
                    ex.append(f"t={r['inst'][i]} glibc={a} lib={b}" if not NOV else f"t={r['inst'][i]} kinds={'o' if a[0] != b[0] else ''}{'a' if a[2] != b[2] else ''}{'d' if a[1] != b[1] else ''}")
                why.append(f"{c['id']} [{lib}] {v}: {len(bad)}/{len(r['res'])} instants differ in offset/abbr, {len(dbad)} in DST flag; " + "; ".join(ex))
        if v in ("rejects", "both-invalid", "crash"): why.append(f"{c['id']} [{lib}] {v}: {st[:110]}")
        verd[c["id"]][lib] = v
summ = {lib: dict(counts=dict(Counter(verd[c["id"]][lib] for c in cases)), dst_flag_only=dstonly[lib]) for lib in names}
for lib in names: summ[lib]["agree_or_both_invalid"] = summ[lib]["counts"].get("agree", 0) + summ[lib]["counts"].get("both-invalid", 0)
json.dump(dict(n=len(cases), glibc_fallback=sum(fallback(c, ref[c["id"]]) for c in cases), libs=summ), open(pre + ".summary.json", "w"), indent=1)
code = {"agree": "A", "both-invalid": "R", "differ": "D", "rejects": "V", "accepts-fallback": "F", "crash": "C"}
with open(pre + ".report.txt", "w") as f:
    f.write(f"{len(cases)} TZ strings; glibc fallback (offset 0, no DST, not a zero-offset string) on {sum(fallback(c, ref[c['id']]) for c in cases)}\n")
    for lib in names: f.write(f"{lib:32s} agree(+both-invalid) {summ[lib]['agree_or_both_invalid']:4d}  {json.dumps(summ[lib]['counts'], sort_keys=True)}  DST-flag-only differences {dstonly[lib]}\n")
    if not NOV:
        f.write("\nverdict matrix (A agree, R both invalid, D differ, V rejects a string glibc evaluates, F evaluates a string glibc falls back on, C crash):\n")
        f.write("id   glibc | " + " ".join(str(i) for i in range(1, len(names) + 1)) + "   " + "  ".join(f"{i}={n}" for i, n in enumerate(names, 1)) + "\n")
        for c in cases:
            f.write(f"{c['id']} {'fallb' if fallback(c, ref[c['id']]) else 'ok   '} | " + " ".join(code[verd[c['id']][l]] for l in names) + f"   {(('sha256:' + hashlib.sha256(c['tz'].encode('latin-1')).hexdigest()[:12]) if os.environ.get('HIDE_TZ') else c['tz'])}  ({c['desc']})\n")
open(pre + ".why.txt", "w").write("\n".join(why) + "\n")
