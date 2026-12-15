#!/usr/bin/env python3
"""Score each (case, library) against git apply. Usage: analyze.py cases.json ref.json libs.json out_prefix [--no-values]
Per file a library reports (old, new, added, deleted, binary). Its path is the new name, or the old name when the new
one is empty or /dev/null; it matches git's path when equal as is or after removing one leading directory (patch
-p1), since some libraries strip a/ and b/ and others do not. Binary files: git reports "-" counts; libraries with a
binary flag (unidiff (Python), go-gitdiff) must set it; for the others the reference becomes 0 added, 0 deleted.
git's "No valid patches in input" (nothing to apply) counts as an empty file list, not a rejection.
Classes: A same files and counts; W both read and the lists differ (kinds: missing file, extra file, path, counts,
binary); R the library fails, crashes or hangs where git reads the patch; L the library reads a patch git rejects
(it reports at least one file); B git rejects and the library fails or reports nothing. agree = A + B."""
import json, re, sys
from collections import Counter
BIN = {"unidiff (Python)", "go-gitdiff (Go)"}
def strip1(p): return p.split("/", 1)[1] if p and "/" in p else None
def lpath(f):
    old, new = f[0], f[1]
    return new if new not in (None, "", "/dev/null") else old
def ref_files(r, lib):
    out = []
    for p, a, d in r["files"]:
        if a == "-": out.append((p, "bin", "bin") if lib in BIN else (p, 0, 0))
        else: out.append((p, a, d))
    return out
def score(r, o, lib):
    empty = r["status"] == "reject" and r["message"].startswith("error: No valid patches")
    if r["status"] == "reject" and not empty:
        if o["status"] != "ok" or not o["files"]: return "B", []
        return "L", []
    if o["status"] != "ok": return "R", []
    want = ref_files(r, lib) if not empty else []
    got = [(lpath(f), "bin" if f[4] else f[2], "bin" if f[4] else f[3]) for f in o["files"]]
    used = [False] * len(got); bad = []; miss = []
    for w in want:
        k = next((i for i, g in enumerate(got) if not used[i] and (g[0] == w[0] or strip1(g[0]) == w[0])), None)
        if k is None: miss.append(w); continue
        used[k] = True; g = got[k]
        if g[1:] != w[1:]: bad.append("binary" if "bin" in (g[1], w[1]) else "counts")
    extra = [g for i, g in enumerate(got) if not used[i]]
    n = min(len(miss), len(extra)); bad += ["path"] * n
    bad += ["missing file"] * (len(miss) - n) + ["extra file"] * (len(extra) - n)
    return ("A", []) if not bad else ("W", sorted(set(bad)))
def errkind(m):
    """Error kind without patch content: quoted text removed, digits as N, at most the first two ': ' parts."""
    if not m: return None
    m = re.sub(r'"[^"]*"|\'[^\']*\'|`[^`]*`', "…", m.split("\n")[0]); m = re.sub(r"\d+", "N", m)
    return ": ".join(m.split(": ")[:2])[:80]
def main():
    nov = "--no-values" in sys.argv; sys.argv = [a for a in sys.argv if a != "--no-values"]
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3])); pre = sys.argv[4]
    names = sorted({n for v in libs.values() for n in v}); tally = {n: Counter() for n in names}; devs = []; pg = {}
    for c in cases:
        r = ref[c["id"]]; dev = {}
        g = pg.setdefault(c.get("group", ""), Counter()); g["cases"] += 1
        for n in names:
            o = libs[c["id"]][n]; cls, bad = score(r, o, n); tally[n][cls] += 1
            if cls in "AB": g[n] += 1
            else: dev[n] = dict(cls=cls, bad=bad, status=o["status"], message=None if nov else o.get("message"), kind=errkind(o.get("message")) if cls == "R" else None, got=None if nov else o["files"])
        if dev: devs.append(dict(id=c["id"], group=c.get("group", ""), desc=c.get("desc", ""), ref_status=r["status"], ref=None if nov else (r.get("files") if r["status"] == "ok" else r["message"]), dev=dev))
    ro = Counter("reject: " + re.sub(r" at line \d+.*| \(.*", "", ref[c["id"]]["message"]) if ref[c["id"]]["status"] == "reject" else "ok" for c in cases)
    S = dict(cases=len(cases), reference_outcomes=dict(sorted(ro.items())), cases_with_any_deviation=len(devs),
             tally={n: dict(sorted(t.items())) for n, t in tally.items()}, agree={n: t["A"] + t["B"] for n, t in tally.items()},
             per_group={k: dict(v) for k, v in sorted(pg.items())}, deviations=devs)
    json.dump(S, open(pre + ".summary.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)
    with open(pre + ".report.txt", "w") as f:
        f.write(f"cases {len(cases)}; git apply: " + ", ".join(f"{k} {v}" for k, v in sorted(ro.items())) + f"; cases where at least one library deviates: {len(devs)}\n\n")
        f.write(f"{'library':28s} agree   A   W   R   L   B\n")
        for n in names:
            t = tally[n]; f.write(f"{n:28s} {t['A'] + t['B']:5d} " + " ".join(f"{t[k]:3d}" for k in "AWRLB") + "\n")
        f.write("\ndeviations:\n")
        for r in devs:
            f.write(f"\n{r['id']} [{r['group']}] {r['desc']} (git: {r['ref_status']}" + ("" if nov else f" {json.dumps(r['ref'], ensure_ascii=False)}") + ")\n")
            for n, d in r["dev"].items():
                f.write(f"  {n}: {d['cls']}" + (f" ({', '.join(d['bad'])})" if d["bad"] else "") + ("" if d["status"] == "ok" else f" {d['status']}") + ("" if nov else (f" got={json.dumps(d['got'], ensure_ascii=False)}" if d["got"] else "") + (f" msg={d['message'][:120]!r}" if d.get("message") else "")) + "\n")
    print(open(pre + ".report.txt").read().split("\ndeviations:")[0])
if __name__ == "__main__": main()
