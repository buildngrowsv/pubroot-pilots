#!/usr/bin/env python3
"""Score each (case, library) against GNU libgettextpo. Usage: analyze.py cases.json ref.json libs.json out_prefix [--no-values]
An entry is (obsolete, msgctxt, msgid, msgid_plural, msgstr list, fuzzy); the header entry (msgid "" without context)
is left out on both sides. Entries are compared as multisets. Where a library has no model for a feature (its adapter
lists it as unsupported) the reference is reduced the same way first: "fuzzy" sets every fuzzy flag to false,
"obsolete" drops obsolete reference entries, "ctx-empty" maps an empty msgctxt to no msgctxt.
Classes per (case, library): A same entries; W both load, entries differ; R library fails where libgettextpo loads;
L library loads where libgettextpo reports an error; B both reject.
Differences in W are attributed by entry key (obsolete, msgctxt, msgid): missing, extra, msgstr, plural, fuzzy.
Writes <prefix>.summary.json and <prefix>.report.txt."""
import json, re, sys
def redact(t): return re.sub(r"\"[^\"]*\"|'[^']*'", '"…"', t)  # --no-values: no quoted file text
from collections import Counter
def key(e): return (e["obsolete"], e["ctx"] is None, e["ctx"] or "", e["id"])
def tup(e): return (e["plural"] or "", tuple(e["str"]), e["fuzzy"])
def reduce(entries, uns):
    out = []
    for e in entries:
        e = dict(e)
        if "obsolete" in uns and e["obsolete"]: continue
        if "fuzzy" in uns: e["fuzzy"] = False
        if "ctx-empty" in uns and e["ctx"] == "": e["ctx"] = None
        out.append(e)
    return out
def diff(ref, lib):
    a, b = {}, {}
    for e in ref: a.setdefault(key(e), []).append(tup(e))
    for e in lib: b.setdefault(key(e), []).append(tup(e))
    kinds = Counter()
    for k in set(a) | set(b):
        x, y = sorted(a.get(k, [])), sorted(b.get(k, []))
        if x == y: continue
        if len(x) > len(y): kinds["missing"] += 1
        elif len(y) > len(x): kinds["extra"] += 1
        else:
            for p, q in zip(x, y):
                if p[0] != q[0]: kinds["plural"] += 1
                if p[1] != q[1]: kinds["msgstr"] += 1
                if p[2] != q[2]: kinds["fuzzy"] += 1
    return sorted(kinds)
def score(r, o):
    if r["status"] != "ok": return ("B" if o["status"] != "ok" else "L"), []
    if o["status"] != "ok": return "R", []
    uns = set(o.get("unsupported", []))
    bad = diff(reduce(r["entries"], uns), [e for e in o["entries"] if True])
    return ("W" if bad else "A"), bad
def main():
    nov = "--no-values" in sys.argv; sys.argv = [a for a in sys.argv if a != "--no-values"]
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3])); pre = sys.argv[4]
    names = sorted(next(iter(libs.values())).keys())
    tally = {n: Counter() for n in names}; kinds = {n: Counter() for n in names}; rows = []
    msgfmt_only = [c["id"] for c in cases if ref[c["id"]]["status"] == "ok" and ref[c["id"]].get("msgfmt_rc") not in (0, None)]
    loads_msgfmt_only = {n: sum(1 for i in msgfmt_only if libs[i][n]["status"] == "ok") for n in names}
    for c in cases:
        r = ref[c["id"]]; dev = {}
        for n in names:
            o = libs[c["id"]][n]; cls, bad = score(r, o); tally[n][cls] += 1
            for k in bad: kinds[n][k] += 1
            if cls not in "AB":
                dev[n] = dict(cls=cls, status=redact(o["status"]) if nov else o["status"], bad=bad, got=None if nov else o["entries"])
        if dev:
            rows.append(dict(id=c["id"], group=c.get("group", ""), note=c.get("desc", ""), ref_status=r["status"],
                             ref_errors=[(redact if nov else str)(m["text"].split("\n")[0]) for m in r.get("messages", []) if m["severity"] != "warning"][:3],
                             ref=None if nov else r["entries"], dev=dev))
    groups = list(dict.fromkeys(c.get("group", "") for c in cases))
    agree = {n: tally[n]["A"] + tally[n]["B"] for n in names}
    per_group = {g: dict(cases=sum(1 for c in cases if c.get("group", "") == g),
                         **{n: sum(1 for c in cases if c.get("group", "") == g and not any(x["id"] == c["id"] and n in x["dev"] for x in rows)) for n in names})
                 for g in groups}
    summ = dict(cases=len(cases), ref_rejects=sum(1 for c in cases if ref[c["id"]]["status"] != "ok"),
                msgfmt_only_rejects=len(msgfmt_only), loads_where_only_msgfmt_rejects=loads_msgfmt_only,
                cases_with_any_deviation=len(rows), tally={n: dict(tally[n]) for n in names}, agree=agree,
                difference_kinds={n: dict(kinds[n]) for n in names}, per_group=per_group, deviations=rows)
    json.dump(summ, open(pre + ".summary.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)
    with open(pre + ".report.txt", "w") as f:
        f.write(f"cases {len(cases)} (libgettextpo reports an error in {summ['ref_rejects']}; msgfmt also fails on {len(msgfmt_only)} more); "
                f"cases where at least one library deviates: {len(rows)}\n\n")
        f.write(f"{'library':24s} agree   A   W   R   L   B | kinds of entry difference (cases)\n")
        for n in names:
            t = tally[n]
            f.write(f"{n:24s} {agree[n]:5d} {t['A']:3d} {t['W']:3d} {t['R']:3d} {t['L']:3d} {t['B']:3d} | " + ", ".join(f"{k} {v}" for k, v in sorted(kinds[n].items())) + "\n")
        f.write("\nfiles libgettextpo reads but msgfmt rejects, loaded by: " + ", ".join(f"{n}={v}" for n, v in loads_msgfmt_only.items()) + "\n")
        if groups != [""]:
            f.write("\nper group (agree / cases):\n")
            for g, d in per_group.items(): f.write(f"  {g} ({d['cases']:2d}): " + ", ".join(f"{n}={d[n]}" for n in names) + "\n")
        f.write("\ndeviations:\n")
        for r in rows:
            f.write(f"\n{r['id']} [{r['group']}] {r['note']} (libgettextpo: {r['ref_status']}" + (f"; {'; '.join(r['ref_errors'])}" if r["ref_errors"] else "") + ")\n")
            if not nov: f.write(f"  ref: {json.dumps(r['ref'], ensure_ascii=False)}\n")
            for n, d in r["dev"].items():
                s = d["status"] if d["cls"] == "R" else ""
                f.write(f"  {n}: {d['cls']} {s} {','.join(d['bad'])}" + ("" if nov or d["cls"] == "R" else f" got={json.dumps(d['got'], ensure_ascii=False)}") + "\n")
    print(open(pre + ".report.txt").read().split("\ndeviations:")[0])
if __name__ == "__main__": main()
