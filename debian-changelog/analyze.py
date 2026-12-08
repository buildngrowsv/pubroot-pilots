#!/usr/bin/env python3
"""Score each (case, library) against dpkg-parsechangelog. Usage: analyze.py cases.json ref.json libs.json out_prefix [--no-values]
Per (case, library):
  A  agree: same number of entries and, entry by entry, the same source, version, distribution, urgency, maintainer
     and date (date: the raw string; for a library that only exposes a parsed time, its Unix time equals dpkg's
     Timestamp). A field dpkg leaves empty must also be empty in the library; "unknown", which dpkg-parsechangelog and
     python-debian print for a source, version or urgency they could not read, counts as empty.
  D  agree except that the urgency differs only in letter case (dpkg lower-cases it)
  W  both parse, at least one entry count or field differs
  R  library fails (error, exception, panic) on a file from which dpkg reads at least one entry
  L  library returns entries where dpkg reads none
  B  both read nothing
--no-values (real-world sample): rows keep case id, class, entry index and field names, never field values.
Writes <prefix>.summary.json and <prefix>.report.txt."""
import json, sys
from collections import Counter
UNK = {"source", "version", "urgency"}  # dpkg and python-debian write "unknown" for an unparsed header field
F = ["source", "version", "distribution", "urgency", "maintainer", "date"]
def cmp_entry(g, l):
    bad, folded = [], False
    for k in F:
        gv = g.get(k) or None
        if k in UNK and gv == "unknown": gv = None
        if k == "date" and "date" not in l and "timestamp" in l:
            if (g.get("timestamp") or None) != (l["timestamp"] or None): bad.append("date")
            continue
        lv = l.get(k) or None
        if isinstance(lv, str): lv = lv.strip() or None
        if k in UNK and lv == "unknown": lv = None
        if gv == lv: continue
        if k == "urgency" and gv and lv and gv.lower() == lv.lower(): folded = True; continue
        bad.append(k)
    return bad, folded
def score(r, o):
    rn, ok = len(r["entries"]), o["status"] == "ok"
    ln = len(o["entries"]) if ok else 0
    if rn == 0 and ln == 0: return "B", []
    if rn == 0: return "L", []
    if not ok: return "R", []
    bad = []; folded = False
    if rn != ln: bad.append(("count", f"{rn}->{ln}"))
    for i, (g, l) in enumerate(zip(r["entries"], o["entries"])):
        b, f = cmp_entry(g, l); folded |= f
        if b: bad.append((i, b))
    if bad: return "W", bad
    return ("D" if folded else "A"), []
def main():
    nov = "--no-values" in sys.argv; sys.argv = [a for a in sys.argv if a != "--no-values"]
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3])); pre = sys.argv[4]
    names = sorted(next(iter(libs.values())).keys())
    tally = {n: Counter() for n in names}; fields = {n: Counter() for n in names}; rows = []; split = 0
    entries_total = 0; entries_agree = {n: 0 for n in names}
    for c in cases:
        r = ref[c["id"]]; entries_total += len(r["entries"]); dev = {}
        for n in names:
            o = libs[c["id"]][n]; cls, bad = score(r, o); tally[n][cls] += 1
            if o["status"] == "ok":
                for g, l in zip(r["entries"], o["entries"]):
                    if not cmp_entry(g, l)[0]: entries_agree[n] += 1
            for i, b in bad:
                if i == "count": fields[n]["entry count"] += 1
                else:
                    for k in b: fields[n][k] += 1
            if cls not in "ADB": dev[n] = dict(cls=cls, status=o["status"], bad=bad,
                                                  got=None if nov else o["entries"][:3])
        if dev:
            split += 1
            rows.append(dict(id=c["id"], group=c.get("group", ""), note=c.get("note", ""),
                             ref=None if nov else r["entries"][:3], warnings=None if nov else r["warnings"], dev=dev))
    groups = list(dict.fromkeys(c.get("group", "") for c in cases))
    agree = {n: tally[n]["A"] + tally[n]["D"] + tally[n]["B"] for n in names}
    summ = dict(cases=len(cases), dpkg_entries=entries_total, cases_with_any_deviation=split, tally={n: dict(tally[n]) for n in names},
                agree=agree, entries_agree=entries_agree, field_differences={n: dict(fields[n]) for n in names},
                per_group={g: dict(cases=sum(1 for c in cases if c.get("group", "") == g),
                                   **{n: sum(1 for c in cases if c.get("group", "") == g and not any(x["id"] == c["id"] and n in x["dev"] for x in rows)) for n in names}) for g in groups},
                deviations=rows)
    json.dump(summ, open(pre + ".summary.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)
    with open(pre + ".report.txt", "w") as f:
        f.write(f"cases {len(cases)} ({entries_total} dpkg entries); cases where at least one library deviates: {split}\n\n")
        f.write(f"{'library':26s} agree   A   D   W   R   L   B | entries agreeing | field differences\n")
        for n in names:
            t = tally[n]
            f.write(f"{n:26s} {agree[n]:5d} {t['A']:3d} {t['D']:3d} {t['W']:3d} {t['R']:3d} {t['L']:3d} {t['B']:3d} | {entries_agree[n]:7d}/{entries_total:<7d} | "
                    + ", ".join(f"{k} {v}" for k, v in sorted(fields[n].items())) + "\n")
        if groups != [""]:
            f.write("\nper group (agree / cases):\n")
            for g, d in summ["per_group"].items(): f.write(f"  {g} ({d['cases']:2d}): " + ", ".join(f"{n}={d[n]}" for n in names) + "\n")
        f.write("\ndeviations:\n")
        for r in rows:
            f.write(f"\n{r['id']} [{r['group']}] {r['note']}\n")
            if not nov: f.write(f"  dpkg: {json.dumps(r['ref'], ensure_ascii=False)}\n")
            for n, d in r["dev"].items():
                s = d["status"] if d["cls"] in "RL" and d["status"] != "ok" else ""
                f.write(f"  {n}: {d['cls']} {s} {json.dumps(d['bad'])}" + ("" if nov else f" got={json.dumps(d['got'], ensure_ascii=False)}") + "\n")
    print(open(pre + ".report.txt").read().split("\ndeviations:")[0])
if __name__ == "__main__": main()
