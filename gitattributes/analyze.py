#!/usr/bin/env python3
"""Score each (case, library) against git check-attr. Usage: analyze.py cases.json ref.json libs.json out_prefix [--no-values]
Per (case, library):
  A  agree: every queried path gets exactly Git's specified attributes (name and state or value)
  W  the library loads the files but at least one path gets a different attribute set
  E  the library loads the files but fails (exception or panic) on at least one path, and no path differs otherwise
  R  the library refuses to load the case's attribute files (an error from the loading call)
Per path, a difference is classed as: missing (Git specifies, library does not), extra (library specifies, Git does not),
or state (both specify, different state or value). --no-values (real-world sample): rows keep repository, path and
attribute names, not values. Writes <prefix>.summary.json and <prefix>.report.txt."""
import json, sys
from collections import Counter
def diff(g, l):
    out = []
    for k in sorted(set(g) | set(l)):
        if k not in l: out.append(("missing", k, g[k], None))
        elif k not in g: out.append(("extra", k, None, l[k]))
        elif g[k] != l[k]: out.append(("state", k, g[k], l[k]))
    return out
def main():
    nov = "--no-values" in sys.argv; sys.argv = [a for a in sys.argv if a != "--no-values"]
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3])); pre = sys.argv[4]
    names = sorted(next(iter(libs.values())).keys())
    tally = {n: Counter() for n in names}; ptally = {n: Counter() for n in names}; kinds = {n: Counter() for n in names}
    rows = []; split = 0; npaths = 0
    for c in cases:
        r = ref[c["id"]]; dev = {}
        npaths += len(c["paths"])
        for n in names:
            o = libs[c["id"]][n]
            if o["status"] != "ok":
                tally[n]["R"] += 1; ptally[n]["R"] += len(c["paths"]); dev[n] = dict(cls="R", status=o["status"]); continue
            bad = {}; err = {}
            for p in c["paths"]:
                lr = o["results"].get(p, {"__error__": "no result"})
                if "__error__" in lr: err[p] = lr["__error__"]; ptally[n]["E"] += 1; continue
                d = diff(r["paths"].get(p, {}), lr)
                if d:
                    bad[p] = d; ptally[n]["W"] += 1
                    for kind, *_ in d: kinds[n][kind] += 1
                else: ptally[n]["A"] += 1
            cls = "W" if bad else ("E" if err else "A")
            tally[n][cls] += 1
            if cls != "A": dev[n] = dict(cls=cls, bad=bad, err=err)
        if dev:
            split += 1
            rows.append(dict(id=c["id"], group=c.get("group", ""), note=c.get("note", ""), files=None if nov else c["files"],
                             ref=None if nov else r["paths"], warnings=None if nov else r["warnings"], dev=dev))
    groups = list(dict.fromkeys(c.get("group", "") for c in cases))
    summ = dict(cases=len(cases), paths=npaths, cases_with_any_deviation=split,
                case_classes={n: dict(tally[n]) for n in names}, path_classes={n: dict(ptally[n]) for n in names},
                difference_kinds={n: dict(kinds[n]) for n in names},
                per_group={g: dict(cases=sum(1 for c in cases if c.get("group", "") == g),
                                   **{n: sum(1 for c in cases if c.get("group", "") == g and not any(r["id"] == c["id"] and n in r["dev"] for r in rows)) for n in names}) for g in groups},
                deviations=rows)
    json.dump(summ, open(pre + ".summary.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)
    with open(pre + ".report.txt", "w") as f:
        f.write(f"cases {len(cases)} ({npaths} path queries); cases where at least one library deviates: {split}\n\n")
        f.write(f"{'library':22s}  cases: A    W    E    R  | paths: agree  differ  error  refused | missing extra state\n")
        for n in names:
            t, pt, k = tally[n], ptally[n], kinds[n]
            f.write(f"{n:22s}        {t['A']:4d} {t['W']:4d} {t['E']:4d} {t['R']:4d} |        {pt['A']:5d}  {pt['W']:6d}  {pt['E']:5d}  {pt['R']:7d} | {k['missing']:7d} {k['extra']:5d} {k['state']:5d}\n")
        if groups != [""]:
            f.write("\nper group (cases where the library agrees / cases):\n")
            for g, d in summ["per_group"].items():
                f.write(f"  {g} ({d['cases']:3d}): " + ", ".join(f"{n}={d[n]}" for n in names) + "\n")
        f.write("\ndeviations:\n")
        for r in rows:
            f.write(f"\n{r['id']} [{r['group']}] {r['note']}\n")
            if not nov:
                f.write(f"  files: {json.dumps(r['files'], ensure_ascii=False)}\n  git: {json.dumps(r['ref'], ensure_ascii=False, sort_keys=True)}\n")
                if r["warnings"]: f.write(f"  git warnings: {' | '.join(r['warnings'])}\n")
            for n, d in r["dev"].items():
                if d["cls"] == "R": f.write(f"  {n}: R {d['status']}\n"); continue
                parts = []
                for p, ds in d["bad"].items():
                    if nov: parts.append(f"{p}: " + ", ".join(f"{kind} {k}" for kind, k, _, _ in ds))
                    else: parts.append(f"{p}: " + ", ".join(f"{kind} {k} git={g} lib={l}" for kind, k, g, l in ds))
                for p, e in d["err"].items(): parts.append(f"{p}: ERROR {e}")
                f.write(f"  {n}: {d['cls']} " + " ; ".join(parts) + "\n")
    print(open(pre + ".report.txt").read().split("\ndeviations:")[0])
if __name__ == "__main__": main()
