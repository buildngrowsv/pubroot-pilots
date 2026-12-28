#!/usr/bin/env python3
"""Run Python fstab libraries: jc 1.27.0 and pyfstab 0.2.0."""
import json, os, sys
import jc
import pyfstab

def run_jc(path):
    try:
        raw = open(path, "rb").read().decode("utf-8", errors="surrogateescape")
        rows = jc.parse("fstab", raw)
        entries = []
        for r in rows:
            entries.append({
                "source": (r.get("fs_spec") or "").encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace"),
                "target": (r.get("fs_file") or "").encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace"),
                "fstype": (r.get("fs_vfstype") or "").encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace"),
                "options": (r.get("fs_mntops") or "").encode("utf-8", errors="surrogateescape").decode("utf-8", errors="replace"),
                "freq": int(r["fs_freq"]) if r.get("fs_freq") is not None else 0,
                "passno": int(r["fs_passno"]) if r.get("fs_passno") is not None else 0,
            })
        return {"ok": True, "entries": entries}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}", "entries": []}

def run_pyfstab(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            ft = pyfstab.Fstab().read_file(fh)
        entries = []
        for e in ft.entries:
            entries.append({
                "source": str(e.device),
                "target": str(e.dir),
                "fstype": str(e.type),
                "options": str(e.options),
                "freq": int(e.dump),
                "passno": int(e.fsck),
            })
        return {"ok": True, "entries": entries}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:120]}", "entries": []}

if __name__ == "__main__":
    case_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    files = sorted(f for f in os.listdir(case_dir) if f.endswith(".fstab"))
    for name, fn in [("py_jc", run_jc), ("py_pyfstab", run_pyfstab)]:
        res = {f[:-6]: fn(os.path.join(case_dir, f)) for f in files}
        with open(os.path.join(out_dir, f"{name}.json"), "w") as out:
            json.dump(res, out, indent=2, sort_keys=True)
        print(f"{name}: {len(res)} cases")
