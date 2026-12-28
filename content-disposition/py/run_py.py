#!/usr/bin/env python3
import json, os, sys
import werkzeug.http as wh
from aiohttp.multipart import parse_content_disposition
from python_multipart.multipart import parse_options_header as pm_parse

def run_werkzeug(h):
    try:
        disp, params = wh.parse_options_header(h)
        fn = params.get("filename")
        return {"ok": True, "disp": (disp or "").lower(), "filename": fn}
    except Exception as e:
        return {"ok": False, "disp": "", "filename": None, "error": f"{type(e).__name__}: {str(e)[:120]}"}

def run_aiohttp(h):
    try:
        disp, params = parse_content_disposition(h)
        if disp is None and not params:
            return {"ok": False, "disp": "", "filename": None, "error": "None"}
        fn = params.get("filename*") if "filename*" in params else params.get("filename")
        return {"ok": True, "disp": (disp or "").lower(), "filename": fn}
    except Exception as e:
        return {"ok": False, "disp": "", "filename": None, "error": f"{type(e).__name__}: {str(e)[:120]}"}

def run_pymultipart(h):
    try:
        disp_b, params = pm_parse(h.encode("utf-8"))
        disp = disp_b.decode("utf-8", errors="replace").lower() if disp_b else ""
        fn_b = params.get(b"filename*") if b"filename*" in params else params.get(b"filename")
        fn = fn_b.decode("utf-8", errors="replace") if fn_b is not None else None
        return {"ok": True, "disp": disp, "filename": fn}
    except Exception as e:
        return {"ok": False, "disp": "", "filename": None, "error": f"{type(e).__name__}: {str(e)[:120]}"}

if __name__ == "__main__":
    cases = json.load(open(sys.argv[1]))
    out_dir = sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    for name, fn in [("py_werkzeug", run_werkzeug), ("py_aiohttp", run_aiohttp), ("py_multipart", run_pymultipart)]:
        res = {c["id"]: fn(c["header"]) for c in cases}
        with open(os.path.join(out_dir, f"{name}.json"), "w") as f:
            json.dump(res, f, indent=2, sort_keys=True)
        print(f"{name}: {len(res)} cases")
