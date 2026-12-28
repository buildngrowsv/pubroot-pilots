#!/usr/bin/env python3
"""Compare 6 fstab parsers against util-linux libmount (findmnt 2.41.5)."""
import json, os, sys

LIBS = ["py_jc", "py_pyfstab", "go_fstab", "go_mntent", "rs_fstab", "rs_fstable"]

def norm_entry(e):
    # Canonical tuple for exact comparison against findmnt (libmount).
    # Note: go-fstab stores MntOps as a map, so option order may vary; we check both exact and option-set match!
    return (
        e["source"],
        e["target"],
        e["fstype"],
        e["options"],
        int(e["freq"]),
        int(e["passno"]),
    )

def norm_entry_optset(e):
    opts = tuple(sorted(x for x in e["options"].split(",") if x != "")) if e["options"] else ()
    return (
        e["source"],
        e["target"],
        e["fstype"],
        opts,
        int(e["freq"]),
        int(e["passno"]),
    )

def compare_one(ref, lib, optset=False):
    fn = norm_entry_optset if optset else norm_entry
    ref_e = [fn(x) for x in ref["entries"]]
    if not lib["ok"]:
        # If ref had 0 entries AND a parse error, a library returning an error agrees on rejection;
        # otherwise if ref parsed entries (even skipping a bad line) or accepted empty/comment file, library error disagrees.
        if len(ref_e) == 0 and ref.get("parse_err"):
            return "A", "both_reject"
        return "E", f"lib_err:{(lib.get('error') or '')[:60]}"
    lib_e = [fn(x) for x in lib["entries"]]
    if ref_e == lib_e:
        return "A", "match"
    if len(ref_e) != len(lib_e):
        return "D", f"count:{len(ref_e)}vs{len(lib_e)}"
    # Find first differing field
    for i, (a, b) in enumerate(zip(ref_e, lib_e)):
        if a != b:
            fields = ["source", "target", "fstype", "options", "freq", "passno"]
            diffs = [fields[j] for j in range(6) if a[j] != b[j]]
            return "D", f"field:{','.join(diffs)}"
    return "D", "diff"

def eval_dir(res_dir, cases_meta=None):
    ref = json.load(open(os.path.join(res_dir, "ref.json")))
    libs = {k: json.load(open(os.path.join(res_dir, f"{k}.json"))) for k in LIBS}
    cids = sorted(ref.keys())
    matrix = {}
    summary = {k: {"A": 0, "D": 0, "E": 0, "A_optset": 0} for k in LIBS}
    by_cat = {}
    for cid in cids:
        matrix[cid] = {}
        cat = cases_meta[cid]["cat"] if cases_meta and cid in cases_meta else "realworld"
        if cat not in by_cat:
            by_cat[cat] = {"n": 0, **{k: 0 for k in LIBS}}
        by_cat[cat]["n"] += 1
        for k in LIBS:
            v, reason = compare_one(ref[cid], libs[k][cid], optset=False)
            v2, _ = compare_one(ref[cid], libs[k][cid], optset=True)
            matrix[cid][k] = {"v": v, "v_optset": v2, "reason": reason}
            summary[k][v] += 1
            if v2 == "A":
                summary[k]["A_optset"] += 1
                by_cat[cat][k] += 1
    return {"n": len(cids), "summary": summary, "by_cat": by_cat, "matrix": matrix}

if __name__ == "__main__":
    root = sys.argv[1]
    cases = {c["id"]: c for c in json.load(open(os.path.join(root, "cases.json")))}
    fixed = eval_dir(os.path.join(root, "results", "fixed"), cases)
    out = {"fixed": fixed}
    rw_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "results", "realworld")
    if os.path.exists(os.path.join(rw_dir, "ref.json")):
        out["realworld"] = eval_dir(rw_dir)
    with open(os.path.join(root, "results", "summary.json"), "w") as f:
        json.dump(out, f, indent=2, sort_keys=True)
    print("=== FIXED (n=%d) ===" % fixed["n"])
    for k in LIBS:
        s = fixed["summary"][k]
        print(f"  {k:12s}: exact A={s['A']:2d} D={s['D']:2d} E={s['E']:2d} | optset A={s['A_optset']:2d}/{fixed['n']}")
    print("=== BY CATEGORY (optset A) ===")
    for cat, row in sorted(fixed["by_cat"].items()):
        vals = " ".join(f"{k.split('_')[1][:6]}={row[k]:2d}" for k in LIBS)
        print(f"  {cat:12s} (n={row['n']:2d}): {vals}")
    if "realworld" in out:
        rw = out["realworld"]
        print("=== REALWORLD (n=%d) ===" % rw["n"])
        for k in LIBS:
            s = rw["summary"][k]
            print(f"  {k:12s}: exact A={s['A']:2d} D={s['D']:2d} E={s['E']:2d} | optset A={s['A_optset']:2d}/{rw['n']}")
