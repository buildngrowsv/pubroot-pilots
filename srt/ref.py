#!/usr/bin/env python3
import json, os, re, subprocess, sys

def parse_ffprobe_hex(data_str):
    # ffprobe -show_data formats lines like: "00000000: 4865 6c6c 6f ...   Hello"
    hex_bytes = bytearray()
    for line in data_str.splitlines():
        if len(line) >= 10 and line[8:10] == ": ":
            hex_col = line[10:50]
            hex_part = re.sub(r"\s+", "", hex_col)
            if hex_part and len(hex_part) % 2 == 0:
                hex_bytes.extend(bytes.fromhex(hex_part))
    return bytes(hex_bytes).decode("utf-8", errors="replace")

def run_ffprobe(path):
    p = subprocess.run(
        ["ffprobe", "-v", "error", "-f", "srt", "-show_packets", "-show_data", "-of", "json", path],
        capture_output=True, text=False
    )
    stderr = p.stderr.decode("utf-8", errors="replace").strip().replace(os.path.dirname(path) + "/", "")
    if p.returncode != 0:
        return {"ok": False, "error": stderr[:120] or f"rc={p.returncode}", "cues": []}
    try:
        d = json.loads(p.stdout.decode("utf-8", errors="replace"))
    except Exception as e:
        return {"ok": False, "error": f"json:{e}", "cues": []}
    cues = []
    for pkt in d.get("packets", []):
        if pkt.get("codec_type") != "subtitle":
            continue
        start = int(pkt.get("pts", 0))
        dur = int(pkt.get("duration", 0))
        text = parse_ffprobe_hex(pkt.get("data", ""))
        text = text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n")
        cues.append({"start": start, "end": start + dur, "text": text})
    return {"ok": True, "cues": cues}

if __name__ == "__main__":
    case_dir, out_path = sys.argv[1], sys.argv[2]
    files = sorted(f for f in os.listdir(case_dir) if f.endswith(".srt"))
    res = {f[:-4]: run_ffprobe(os.path.join(case_dir, f)) for f in files}
    json.dump(res, open(out_path, "w"), indent=2, sort_keys=True)
    print(f"ref (ffmpeg/ffprobe): {len(res)} cases")
