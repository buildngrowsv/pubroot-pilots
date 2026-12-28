#!/usr/bin/env python3
import json, os, sys
import srt, pysrt, pysubs2

def norm_t(t):
    return (t or "").replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")

def run_srt(path):
    try:
        text = open(path, "r", encoding="utf-8").read()
        cues = [{"start": int(round(x.start.total_seconds() * 1000)),
                 "end": int(round(x.end.total_seconds() * 1000)),
                 "text": norm_t(x.content)} for x in srt.parse(text)]
        return {"ok": True, "cues": cues}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:100]}", "cues": []}

def run_pysrt(path):
    try:
        text = open(path, "r", encoding="utf-8").read()
        cues = [{"start": int(x.start.ordinal), "end": int(x.end.ordinal),
                 "text": norm_t(x.text)} for x in pysrt.from_string(text)]
        return {"ok": True, "cues": cues}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:100]}", "cues": []}

def run_pysubs2(path):
    try:
        text = open(path, "r", encoding="utf-8").read()
        subs = pysubs2.SSAFile.from_string(text, format_="srt")
        cues = [{"start": int(x.start), "end": int(x.end),
                 "text": norm_t(x.plaintext)} for x in subs]
        return {"ok": True, "cues": cues}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {str(e)[:100]}", "cues": []}

if __name__ == "__main__":
    case_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    files = sorted(f for f in os.listdir(case_dir) if f.endswith(".srt"))
    for name, fn in [("py_srt", run_srt), ("py_pysrt", run_pysrt), ("py_pysubs2", run_pysubs2)]:
        res = {f[:-4]: fn(os.path.join(case_dir, f)) for f in files}
        json.dump(res, open(os.path.join(out_dir, f"{name}.json"), "w"), indent=2, sort_keys=True)
        print(f"{name}: {len(res)} cases")
