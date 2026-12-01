#!/usr/bin/env python3
"""Compare every library answer with maven-artifact 3.9.16 ComparableVersion (Maven 3.8.5 and 4.0.0-rc-7 scored the same way). Usage: analyze.py cases.json ref.json lib1.json ... --out DIR [--tag NAME]
Classes per (case, library): A agrees (same relation, or both reject), W wrong relation (both give a relation and
they differ), R library rejects a pair the native tool orders (Rw when the tool only warned), L library orders a
pair the native tool rejects, X inconsistent (none of <, =, > holds for the library's two objects, or compareTo and equals disagree), NA no API for this case. --deviations-only lists only rows with a deviation in the report. Writes DIR/<tag>.summary.json and DIR/<tag>.report.txt."""
import json, sys, os, collections
args = sys.argv[1:]; out = args[args.index("--out") + 1]; tag = args[args.index("--tag") + 1] if "--tag" in args else "cases"
files = [a for a in args[:args.index("--out")]]
cases = json.load(open(files[0])); ref = json.load(open(files[1])); libs = {}
for f in files[2:]:
    for lib, m in json.load(open(f)).items(): libs.setdefault(lib, {}).update(m)
# the two other maven-artifact releases are scored against 3.9.16 like the libraries
for key, name in (("m385", "maven-artifact 3.8.5"), ("m4rc7", "maven-artifact 4.0.0-rc-7")):
    libs[name] = {i: (r[key] if not r[key].startswith("ERR") else "ERR") for i, r in ref.items() if key in r}
REL = {"<", "=", ">"}
def cls(r, x):
    if x == "NA" or x is None: return "NA"
    if x in ("INCOMPARABLE", "INCONSISTENT"): return "X"
    rv = r["rel"]; xv = x if x in REL else "ERR"
    if rv == "ERR": return "A" if xv == "ERR" else "L"
    if xv == "ERR": return "Rw" if r.get("warn") else "R"
    return "A" if rv == xv else "W"
fams = collections.OrderedDict((f, [c for c in cases if c["fam"] == f]) for f in ("mvn",))
summary = dict(n_cases=len(cases), families={}); lines = []
for fam, cs in fams.items():
    if not cs: continue
    fl = sorted(l for l in libs if any(c["id"] in libs[l] for c in cs))
    fs = dict(n=len(cs), libs={}, split_cases=0, cases_with_deviation=[])
    for l in fl:
        cnt = collections.Counter(cls(ref[c["id"]], libs[l].get(c["id"])) for c in cs)
        scored = sum(v for k, v in cnt.items() if k != "NA")
        fs["libs"][l] = dict(scored=scored, agree=cnt["A"], wrong=cnt["W"], rejects=cnt["R"], rejects_warned=cnt["Rw"], lenient=cnt["L"], inconsistent=cnt["X"], na=cnt["NA"])
    for c in cs:
        ans = {l: (libs[l].get(c["id"]) if libs[l].get(c["id"]) in REL or libs[l].get(c["id"]) in (None, "NA", "INCOMPARABLE", "INCONSISTENT") else "ERR") for l in fl}
        vals = {v for v in ans.values() if v not in (None, "NA")}
        if len(vals) > 1: fs["split_cases"] += 1
        dev = {l: cls(ref[c["id"]], libs[l].get(c["id"])) for l in fl}
        if any(v not in ("A", "NA") for v in dev.values()): fs["cases_with_deviation"].append(c["id"])
    summary["families"][fam] = fs
    lines.append(f"== {fam}: {len(cs)} cases; reference " + "maven-artifact 3.9.16 ComparableVersion")
    lines.append("   " + " | ".join(f"{l}: A{fs['libs'][l]['agree']}/{fs['libs'][l]['scored']} W{fs['libs'][l]['wrong']} R{fs['libs'][l]['rejects']} Rw{fs['libs'][l]['rejects_warned']} L{fs['libs'][l]['lenient']} X{fs['libs'][l]['inconsistent']}" for l in fl))
    lines.append(f"   split cases (libraries disagree among themselves): {fs['split_cases']}; cases with any deviation from the reference: {len(fs['cases_with_deviation'])}")
    lines.append(f"{'id':<9} {'a':>28} {'ref':<4} {'b':<28} " + " ".join(f"{l[:14]:<14}" for l in fl))
    for c in cs:
        if "--deviations-only" in args and c["id"] not in fs["cases_with_deviation"]: continue
        r = ref[c["id"]]; rr = r["rel"] + ("w" if r.get("warn") else "")
        cells = []
        for l in fl:
            x = libs[l].get(c["id"]); k = cls(r, x)
            cells.append(f"{(x if x in REL else ('NA' if x == 'NA' else 'INC' if x in ('INCOMPARABLE', 'INCONSISTENT') else 'ERR')) + ('' if k in ('A', 'NA') else ' ' + k):<14}")
        lines.append(f"{c['id']:<9} {c['a']!r:>28} {rr:<4} {c['b']!r:<28} " + " ".join(cells))
    lines.append("")
os.makedirs(out, exist_ok=True)
json.dump(summary, open(os.path.join(out, f"{tag}.summary.json"), "w"), indent=1, sort_keys=True)
open(os.path.join(out, f"{tag}.report.txt"), "w").write("\n".join(lines) + "\n")
print("\n".join(l for l in lines if l.startswith("==") or l.startswith("   ")))
