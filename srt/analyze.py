#!/usr/bin/env python3
"""Compare 8 SubRip (.srt) parsers against FFmpeg 7.1.6 libavformat (ffprobe)."""
import json, os, sys

LIBS = ["py_srt", "py_pysrt", "py_pysubs2", "js_srtp2", "js_subsrt", "go_astisub", "rs_subtp", "rs_srtlib"]

def compare_one(ref, lib, timing_only=False):
    if not ref["ok"]:
        if not lib["ok"] or len(lib["cues"]) == 0:
            return "A", "both_reject_or_empty"
        return "D", f"accepts_invalid:n={len(lib['cues'])}"
    if not lib["ok"]:
        if len(ref["cues"]) == 0:
            return "A", "ref_empty_lib_err"
        return "E", f"lib_err:{(lib.get('error') or '')[:55]}"
    rc, lc = ref["cues"], lib["cues"]
    if len(rc) != len(lc):
        return "D", f"count:{len(rc)}vs{len(lc)}"
    for a, b in zip(rc, lc):
        if a["start"] != b["start"] or a["end"] != b["end"]:
            return "D", f"time:{a['start']}-{a['end']}vs{b['start']}-{b['end']}"
        if not timing_only and a["text"] != b["text"]:
            return "D", "text"
    return "A", "match"

def eval_dir(res_dir, cases_meta=None):
    ref = json.load(open(os.path.join(res_dir, "ref.json")))
    libs = {k: json.load(open(os.path.join(res_dir, f"{k}.json"))) for k in LIBS}
    cids = sorted(ref.keys())
    matrix = {}
    summary = {k: {"A": 0, "D": 0, "E": 0, "A_time": 0} for k in LIBS}
    by_cat = {}
    for cid in cids:
        matrix[cid] = {}
        cat = cases_meta[cid]["cat"] if cases_meta and cid in cases_meta else "realworld"
        if cat not in by_cat:
            by_cat[cat] = {"n": 0, **{k: 0 for k in LIBS}}
        by_cat[cat]["n"] += 1
        for k in LIBS:
            v, reason = compare_one(ref[cid], libs[k][cid], timing_only=False)
            vt, _ = compare_one(ref[cid], libs[k][cid], timing_only=True)
            matrix[cid][k] = {"v": v, "v_time": vt, "reason": reason}
            summary[k][v] += 1
            if vt == "A":
                summary[k]["A_time"] += 1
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
    json.dump(out, open(os.path.join(root, "results", "summary.json"), "w"), indent=2, sort_keys=True)
    print("=== FIXED (n=%d) ===" % fixed["n"])
    for k in LIBS:
        s = fixed["summary"][k]
        print(f"  {k:12s}: exact A={s['A']:2d}/{fixed['n']} ({100*s['A']/fixed['n']:5.1f}%) D={s['D']:2d} E={s['E']:2d} | timing A={s['A_time']:2d}/{fixed['n']}")
    print("=== BY CATEGORY (exact A) ===")
    for cat, row in sorted(fixed["by_cat"].items()):
        vals = " ".join(f"{k.split('_')[1][:5]}={row[k]:2d}" for k in LIBS)
        print(f"  {cat:12s} (n={row['n']:2d}): {vals}")
    if "realworld" in out:
        rw = out["realworld"]
        print("=== REALWORLD (n=%d) ===" % rw["n"])
        for k in LIBS:
            s = rw["summary"][k]
            print(f"  {k:12s}: exact A={s['A']:2d}/{rw['n']} ({100*s['A']/rw['n']:5.1f}%) D={s['D']:2d} E={s['E']:2d} | timing A={s['A_time']:2d}/{rw['n']}")
