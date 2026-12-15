#!/usr/bin/env python3
"""Score each (case, library) against what Linux (and GNU env) ran. Usage: analyze.py cases.json ref.json libs.json out_prefix [--no-values]
Command libraries (identify, file-identify, shebang-command): the library's command is reduced to (basename of its
first word, remaining words); env forms are already resolved by the libraries themselves. The reference is (basename of
the executed file, argv after argv[0] without the script path). Name libraries (mvdan-sh, go-enry): the library's
value for the file is compared with its own value for "#!/usr/bin/P", P the program that ran ([] if nothing ran).
Classes: A same program and arguments; P same program, different arguments; W different program; N the library
reports nothing where a program runs; L the library reports a program where execution fails or never finishes;
B neither. A, P (for name libraries P cannot occur) and B are listed separately; "agree" = A + B.
Writes <prefix>.summary.json and <prefix>.report.txt."""
import json, sys
from collections import Counter
def base(s): return s.rstrip("/").rsplit("/", 1)[-1] if s else s
def score(r, o, named):
    ran = r["status"] == "ok"
    if o["status"] != "ok": return "R"
    if named:
        mine, want = o["cmd"], o.get("canon", [])
        if not mine and not want: return "B"
        if not mine: return "N"
        if not want: return "L"
        return "A" if mine == want else "W"
    cmd = o["cmd"]
    if not cmd: return "N" if ran else "B"
    if not ran: return "L"
    if base(cmd[0]) != r["program"]: return "W"
    return "A" if cmd[1:] == r["args"] else "P"
def main():
    nov = "--no-values" in sys.argv; sys.argv = [a for a in sys.argv if a != "--no-values"]
    cases = json.load(open(sys.argv[1])); ref = json.load(open(sys.argv[2])); libs = json.load(open(sys.argv[3])); pre = sys.argv[4]
    names = list(next(iter(libs.values())).keys())
    tally = {n: Counter() for n in names}; rows = []
    for c in cases:
        r = ref[c["id"]]; dev = {}
        for n in names:
            o = libs[c["id"]][n]; cls = score(r, o, "cmd" in o and "canon" in o); tally[n][cls] += 1
            if cls not in "AB": dev[n] = dict(cls=cls, status=o["status"], got=None if nov else o["cmd"], canon=None if nov else o.get("canon"))
        if dev:
            rows.append(dict(id=c["id"], group=c.get("group", ""), desc=c.get("desc", ""), ref_status=r["status"],
                             ref=None if nov else (dict(program=r.get("program"), args=r.get("args")) if r["status"] == "ok" else r.get("message", "")), dev=dev))
    groups = list(dict.fromkeys(c.get("group", "") for c in cases))
    agree = {n: tally[n]["A"] + tally[n]["B"] for n in names}
    per_group = {g: dict(cases=sum(1 for c in cases if c.get("group", "") == g),
                         **{n: sum(1 for c in cases if c.get("group", "") == g and not any(x["id"] == c["id"] and n in x["dev"] for x in rows)) for n in names})
                 for g in groups}
    st = Counter(ref[c["id"]]["status"] for c in cases)
    summ = dict(cases=len(cases), reference_outcomes=dict(st), cases_with_any_deviation=len(rows), tally={n: dict(tally[n]) for n in names},
                agree=agree, per_group=per_group, deviations=rows)
    json.dump(summ, open(pre + ".summary.json", "w"), indent=1, sort_keys=True, ensure_ascii=False)
    with open(pre + ".report.txt", "w") as f:
        f.write(f"cases {len(cases)}; reference outcomes: " + ", ".join(f"{k} {v}" for k, v in sorted(st.items())) + f"; cases where at least one library deviates: {len(rows)}\n\n")
        f.write(f"{'library':28s} agree   A   P   W   N   L   B   R\n")
        for n in names:
            t = tally[n]; f.write(f"{n:28s} {agree[n]:5d} " + " ".join(f"{t[k]:3d}" for k in "APWNLBR") + "\n")
        if groups != [""]:
            f.write("\nper group (agree / cases):\n")
            for g, d in per_group.items(): f.write(f"  {g} ({d['cases']:2d}): " + ", ".join(f"{n}={d[n]}" for n in names) + "\n")
        f.write("\ndeviations:\n")
        for r in rows:
            f.write(f"\n{r['id']} [{r['group']}] {r['desc']} (ran: {r['ref_status']}" + ("" if nov else f" {json.dumps(r['ref'], ensure_ascii=False)}") + ")\n")
            for n, d in r["dev"].items():
                f.write(f"  {n}: {d['cls']}" + (f" {d['status']}" if d["cls"] == "R" else "") + ("" if nov else f" got={json.dumps(d['got'], ensure_ascii=False)}" + (f" canon={json.dumps(d['canon'], ensure_ascii=False)}" if d["canon"] is not None else "")) + "\n")
    print(open(pre + ".report.txt").read().split("\ndeviations:")[0])
if __name__ == "__main__": main()
