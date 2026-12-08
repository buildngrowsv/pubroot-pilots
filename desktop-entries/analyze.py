#!/usr/bin/env python3
"""Score each (case, library) against GLib. Usage: analyze.py cases.json ref.json libs.json out_prefix [--no-values]
Values are compared after three equivalences, so that API style is not counted as disagreement: a missing string
equals ""; a missing or unreadable boolean equals false (the spec default, and what GDesktopAppInfo uses); a missing
list equals []. Queries a library has no API for are left out for that library.
Classes per (case, library): A all supported queries agree; W both load, at least one query differs; R library fails
where GLib loads; L library loads where GLib rejects; B both reject.
SPEC lists queries where GLib itself departs from the Desktop Entry Specification; for them the report also says which
libraries return the specification's value.
Writes <prefix>.summary.json and <prefix>.report.txt."""
import json, sys
from collections import Counter
sys.path.insert(0, __file__.rsplit("/", 1)[0]); from common import STRINGS, BOOLS, LISTS, LOCALES
KEYS = STRINGS + BOOLS + LISTS + ["Name@" + l for l in LOCALES]
# Spec, "Localized values for keys", table 1: for lang_COUNTRY@MODIFIER the order is lang_COUNTRY@MODIFIER,
# lang_COUNTRY, lang@MODIFIER, lang. GLib 2.84.4 tries sr@latin before sr_RS.
SPEC = {"T090": {"Name@sr_RS@latin": "Фу-RS"}}
def norm(k, x):
    if k in BOOLS: return bool(x)
    if k in LISTS: return list(x) if x else []
    return x if x not in (None, "") else None
def score_trimmed(r, o):
    """Sensitivity check: the same score with one trailing empty list item dropped from the library's lists."""
    if r["load"] != "ok" or o["status"] != "ok": return score(r, o)[0]
    v = {k: (x[:-1] if k in LISTS and isinstance(x, list) and x and x[-1] == "" else x) for k, x in o["values"].items()}
    return score(r, dict(o, values=v))[0]
def score(r, o):
    if r["load"] != "ok": return ("B" if o["status"] != "ok" else "L"), []
    if o["status"] != "ok": return "R", []
    uns = set(o.get("unsupported", []))
    bad = [k for k in KEYS if k not in uns and norm(k, r["values"].get(k)) != norm(k, o["values"].get(k))]
    return ("W" if bad else "A"), bad
def main():
    nov = "--no-values" in sys.argv; sys.argv = [a for a in sys.argv if a != "--no-values"]
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3])); pre = sys.argv[4]
    names = sorted(next(iter(libs.values())).keys())
    trimmed = Counter()
    tally = {n: Counter() for n in names}; keys = {n: Counter() for n in names}; rows = []; spec = {}
    for c in cases:
        r = ref[c["id"]]; dev = {}
        for n in names:
            o = libs[c["id"]][n]; cls, bad = score(r, o); tally[n][cls] += 1
            if score_trimmed(r, o) in "AB": trimmed[n] += 1
            for k in bad: keys[n][k] += 1
            if cls != "A" and cls != "B":
                dev[n] = dict(cls=cls, status=o["status"], bad=bad, got=None if nov else {k: o["values"].get(k) for k in bad})
        for k, sv in SPEC.get(c["id"], {}).items():
            spec[c["id"] + " " + k] = dict(spec=sv, glib=r["values"].get(k), libs={n: libs[c["id"]][n]["values"].get(k) for n in names})
        if dev:
            rows.append(dict(id=c["id"], group=c.get("group", ""), note=c.get("note", ""), glib_load=r["load"],
                             glib=None if nov else {k: r["values"].get(k) for d in dev.values() for k in d["bad"]}, dev=dev))
    groups = list(dict.fromkeys(c.get("group", "") for c in cases))
    agree = {n: tally[n]["A"] + tally[n]["B"] for n in names}
    per_group = {g: dict(cases=sum(1 for c in cases if c.get("group", "") == g),
                         **{n: sum(1 for c in cases if c.get("group", "") == g and not any(x["id"] == c["id"] and n in x["dev"] for x in rows)) for n in names})
                 for g in groups}
    summ = dict(cases=len(cases), glib_rejects=sum(1 for c in cases if ref[c["id"]]["load"] != "ok"), cases_with_any_deviation=len(rows),
                tally={n: dict(tally[n]) for n in names}, agree=agree, agree_if_trailing_empty_list_item_dropped=dict(trimmed), key_differences={n: dict(keys[n]) for n in names},
                per_group=per_group, spec_notes=spec, deviations=rows)
    json.dump(summ, open(pre + ".summary.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)
    with open(pre + ".report.txt", "w") as f:
        f.write(f"cases {len(cases)} (GLib rejects {summ['glib_rejects']}); cases where at least one library deviates: {len(rows)}\n\n")
        f.write(f"{'library':34s} agree   A   W   R   L   B | differing queries\n")
        for n in names:
            t = tally[n]
            f.write(f"{n:34s} {agree[n]:5d} {t['A']:3d} {t['W']:3d} {t['R']:3d} {t['L']:3d} {t['B']:3d} | " + ", ".join(f"{k} {v}" for k, v in sorted(keys[n].items())) + "\n")
        f.write("\nagree if a trailing empty list item is dropped: " + ", ".join(f"{n}={trimmed[n]}" for n in names) + "\n")
        if groups != [""]:
            f.write("\nper group (agree / cases):\n")
            for g, d in per_group.items(): f.write(f"  {g} ({d['cases']:2d}): " + ", ".join(f"{n}={d[n]}" for n in names) + "\n")
        if spec:
            f.write("\nwhere GLib departs from the specification:\n")
            for k, d in spec.items(): f.write(f"  {k}: spec {d['spec']!r}, GLib {d['glib']!r}; " + ", ".join(f"{n}={v!r}" for n, v in d["libs"].items()) + "\n")
        f.write("\ndeviations:\n")
        for r in rows:
            f.write(f"\n{r['id']} [{r['group']}] {r['note']} (GLib: {r['glib_load']})\n")
            if not nov and r["glib"]: f.write(f"  GLib: {json.dumps(r['glib'], ensure_ascii=False)}\n")
            for n, d in r["dev"].items():
                s = d["status"] if d["cls"] == "R" else ""
                f.write(f"  {n}: {d['cls']} {s} {','.join(d['bad'])}" + ("" if nov or not d["got"] else f" got={json.dumps(d['got'], ensure_ascii=False)}") + "\n")
    print(open(pre + ".report.txt").read().split("\ndeviations:")[0])
if __name__ == "__main__": main()
