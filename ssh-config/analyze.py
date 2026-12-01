#!/usr/bin/env python3
"""Score each (case, library) against ssh -G. Usage: analyze.py cases.json ref.json libs.json out_prefix [--no-values]
--no-values (real-world fixtures): deviation rows keep case id, host, class and key names, not config values.
Classes per (case, library):
  A  agree: ssh and the library both accept, and every scored key agrees
  D  agree after an equivalent representation: %-tokens left for the caller to expand, a literal "none" where ssh
     prints nothing, true/false where ssh prints its alias yes/no, or seconds returned as milliseconds (counted with A in "agree")
  W  both accept, at least one scored key differs
  R  library rejects a file ssh accepts
  L  library accepts a file ssh rejects (lenient)
  B  both reject
Keys a library has no API for (UNSUPPORTED) are not scored for it. Scored keys: hostname, user, port, plus every probed key that ssh or the library sets for this host (ssh value differs
from ssh's -F /dev/null baseline, or the library returns a value). A key the library leaves unset agrees when ssh's value
equals its baseline (the library would fall back to the same default). Writes <prefix>.summary.json and <prefix>.report.txt."""
import json, sys, os, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import KEYS, MULTI
UNSUPPORTED = {"asyncssh": {"localforward", "stricthostkeychecking"},
               "ssh2-config": {"proxycommand", "identitiesonly", "stricthostkeychecking", "serveralivecountmax", "sendenv", "localforward"}}
MS = {"serveraliveinterval", "connecttimeout"}
YN = {"forwardagent", "compression", "identitiesonly", "stricthostkeychecking"}
def expand(v, ctx, key=""):
    if v is None: return None
    if isinstance(v, list): return [expand(x, ctx, key) for x in v]
    def rep(m):
        t = m.group(1)
        return {"%": "%", "h": ctx["n"] if key == "hostname" else ctx["h"], "p": ctx["p"], "r": ctx["r"], "u": "<local>", "n": ctx["n"], "d": "~"}.get(t, m.group(0))
    return re.sub(r"%(.)", rep, v)
def score(case, ref, lib, name=""):
    rs, ls = ref["status"] == "ok", lib["status"] == "ok"
    if not rs and not ls: return "B", []
    if not rs: return "L", []
    if not ls: return "R", []
    rv, base, lv = ref["values"], ref["baseline"], lib["values"]
    ctx = dict(h=rv.get("hostname") or case["host"], p=rv.get("port") or "22", r=rv.get("user") or "<local>", n=case["host"])
    bad, deferred = [], False
    for k in KEYS:
        if k in UNSUPPORTED.get(name, ()): continue
        r, b, l = rv.get(k), base.get(k), lv.get(k)
        if k not in ("hostname", "user", "port") and r == b and l is None: continue
        if l is None:
            if r != b: bad.append(k)
            continue
        if k == "hostname": l = l.lower()
        if l == r: continue
        if expand(l, ctx, k) == expand(r, ctx, k): deferred = True; continue
        if k in ("proxyjump", "proxycommand") and l == "none" and r is None: deferred = True; continue
        if k in YN and {"true": "yes", "false": "no"}.get(l) == r: deferred = True; continue
        if k in MS and r and l.isdigit() and r.isdigit() and int(l) == 1000 * int(r): deferred = True; continue
        bad.append(k)
    if bad: return "W", bad
    return ("D" if deferred else "A"), []
def main():
    nov = "--no-values" in sys.argv; sys.argv = [a for a in sys.argv if a != "--no-values"]
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3])); pre = sys.argv[4]
    names = sorted(next(iter(libs.values())).keys())
    tally = {n: {c: 0 for c in "ADWRLB"} for n in names}; rows = []; split = 0
    for c in cases:
        cl = {n: score(c, ref[c["id"]], libs[c["id"]][n], n) for n in names}
        for n in names: tally[n][cl[n][0]] += 1
        dev = {n: v for n, v in cl.items() if v[0] not in ("A", "D", "B")}
        if dev:
            split += 1
            if nov:
                rows.append(dict(id=c["id"], group=c["group"], host=c["host"], ref_status="ok" if ref[c["id"]]["status"] == "ok" else "ERR",
                                 dev={n: dict(cls=v[0], keys=v[1]) for n, v in dev.items()}))
                continue
            rows.append(dict(id=c["id"], group=c["group"], host=c["host"], note=c["note"], ref_status=ref[c["id"]]["status"],
                             ref={k: v for k, v in ref[c["id"]]["values"].items() if k in ("hostname", "user", "port") or v != ref[c["id"]]["baseline"].get(k)},
                             dev={n: dict(cls=v[0], keys=v[1], status=libs[c["id"]][n]["status"],
                                          got={k: libs[c["id"]][n]["values"].get(k) for k in v[1]}) for n, v in dev.items()}))
    summ = dict(cases=len(cases), cases_with_any_deviation=split, tally=tally,
                agree={n: tally[n]["A"] + tally[n]["D"] + tally[n]["B"] for n in names},
                per_group={g: {n: sum(1 for c in cases if c["group"] == g and score(c, ref[c["id"]], libs[c["id"]][n], n)[0] in "ADB") for n in names}
                           | {"cases": sum(1 for c in cases if c["group"] == g)} for g in dict.fromkeys(c["group"] for c in cases)},
                deviations=rows)
    json.dump(summ, open(pre + ".summary.json", "w"), indent=1, sort_keys=True)
    with open(pre + ".report.txt", "w") as f:
        f.write(f"cases {len(cases)}; cases where at least one library deviates: {split}\n\n")
        f.write(f"{'library':24s} agree  A   D   B   W   R   L\n")
        for n in names:
            t = tally[n]; f.write(f"{n:24s} {summ['agree'][n]:4d} {t['A']:3d} {t['D']:3d} {t['B']:3d} {t['W']:3d} {t['R']:3d} {t['L']:3d}\n")
        f.write("\nper group (agree count / cases):\n")
        for g, d in summ["per_group"].items():
            f.write(f"  {g} ({d['cases']:2d}): " + ", ".join(f"{n}={d[n]}" for n in names) + "\n")
        f.write("\ndeviations:\n")
        for r in rows:
            if nov:
                f.write(f"\n{r['id']} host={r['host']!r} ssh: {r['ref_status']}\n")
                for n, d in r["dev"].items(): f.write(f"  {n}: {d['cls']} {' '.join(d['keys'])}\n")
                continue
            f.write(f"\n{r['id']} [{r['group']}] host={r['host']!r} {r['note']}\n  ssh: {r['ref_status']} {json.dumps(r['ref'], sort_keys=True)}\n")
            for n, d in r["dev"].items():
                f.write(f"  {n}: {d['cls']} {d['status'] if d['cls'] in 'RL' else ''}{json.dumps(d['got'], sort_keys=True) if d['keys'] else ''}\n")
    print(open(pre + ".report.txt").read().split("\ndeviations:")[0])
if __name__ == "__main__": main()
