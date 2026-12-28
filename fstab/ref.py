#!/usr/bin/env python3
"""Reference oracle: util-linux libmount via findmnt --fstab --tab-file <file> --json."""
import json, os, subprocess, sys

def run_findmnt(path):
    p = subprocess.run(
        ["findmnt", "--fstab", "--tab-file", path, "--json",
         "--output", "SOURCE,TARGET,FSTYPE,OPTIONS,FREQ,PASSNO"],
        capture_output=True, text=False
    )
    stderr = p.stderr.decode("utf-8", errors="replace").strip().replace(os.path.dirname(path) + "/", "")
    parse_err = "parse error" in stderr.lower()
    entries = []
    if p.stdout.strip():
        try:
            d = json.loads(p.stdout.decode("utf-8", errors="replace"))
            for row in d.get("filesystems", []):
                entries.append({
                    "source": row.get("source") or "",
                    "target": row.get("target") or "",
                    "fstype": row.get("fstype") or "",
                    "options": row.get("options") or "",
                    "freq": int(row["freq"]) if row.get("freq") is not None else 0,
                    "passno": int(row["passno"]) if row.get("passno") is not None else 0,
                })
        except Exception as e:
            return {"ok": False, "error": f"json:{e}", "stderr": stderr, "entries": []}
    return {
        "ok": True,
        "rc": p.returncode,
        "parse_err": parse_err,
        "stderr": stderr,
        "entries": entries,
    }

if __name__ == "__main__":
    case_dir = sys.argv[1]
    out_path = sys.argv[2]
    files = sorted(f for f in os.listdir(case_dir) if f.endswith(".fstab"))
    res = {}
    for fn in files:
        cid = fn[:-6]
        res[cid] = run_findmnt(os.path.join(case_dir, fn))
    with open(out_path, "w") as f:
        json.dump(res, f, indent=2, sort_keys=True)
    print(f"ref: {len(res)} cases -> {out_path}")
