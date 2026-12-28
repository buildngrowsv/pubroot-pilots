#!/usr/bin/env python3
"""Compare 8 Content-Disposition parsers against Go stdlib mime.ParseMediaType."""
import json, os, sys

LIBS = ["py_werkzeug", "py_aiohttp", "py_multipart", "js_cd", "js_cdh", "js_cdp", "rs_cd", "rs_hcd"]

def compare_one(ref, lib):
    if not ref["ok"]:
        if not lib["ok"]:
            return "A", "both_reject"
        # Reference rejected the header, library returned a result
        return "D", f"accepts_invalid:{lib.get('disp','')}:{repr(lib.get('filename'))[:30]}"
    if not lib["ok"]:
        return "E", f"lib_err:{(lib.get('error') or '')[:55]}"
    if ref["disp"] == lib["disp"] and ref["filename"] == lib["filename"]:
        return "A", "match"
    if ref["disp"] != lib["disp"] and ref["filename"] != lib["filename"]:
        return "D", "disp+filename"
    if ref["disp"] != lib["disp"]:
        return "D", f"disp:{ref['disp']}vs{lib['disp']}"
    return "D", "filename"

def eval_dir(res_dir, cases_meta=None):
    ref = json.load(open(os.path.join(res_dir, "ref.json")))
    libs = {k: json.load(open(os.path.join(res_dir, f"{k}.json"))) for k in LIBS}
    cids = sorted(ref.keys())
    matrix = {}
    summary = {k: {"A": 0, "D": 0, "E": 0} for k in LIBS}
    by_cat = {}
    for cid in cids:
        matrix[cid] = {}
        cat = cases_meta[cid]["cat"] if cases_meta and cid in cases_meta else "realworld"
        if cat not in by_cat:
            by_cat[cat] = {"n": 0, **{k: 0 for k in LIBS}}
        by_cat[cat]["n"] += 1
        for k in LIBS:
            v, reason = compare_one(ref[cid], libs[k][cid])
            matrix[cid][k] = {"v": v, "reason": reason}
            summary[k][v] += 1
            if v == "A":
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
        print(f"  {k:14s}: A={s['A']:2d}/{fixed['n']} ({100*s['A']/fixed['n']:5.1f}%) D={s['D']:2d} E={s['E']:2d}")
    print("=== BY CATEGORY (A) ===")
    for cat, row in sorted(fixed["by_cat"].items()):
        vals = " ".join(f"{k.split('_')[1][:5]}={row[k]:2d}" for k in LIBS)
        print(f"  {cat:12s} (n={row['n']:2d}): {vals}")
    if "realworld" in out:
        rw = out["realworld"]
        print("=== REALWORLD (n=%d) ===" % rw["n"])
        for k in LIBS:
            s = rw["summary"][k]
            print(f"  {k:14s}: A={s['A']:2d}/{rw['n']} ({100*s['A']/rw['n']:5.1f}%) D={s['D']:2d} E={s['E']:2d}")
