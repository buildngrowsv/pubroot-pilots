#!/usr/bin/env python3
"""Reference: GNU ar tvO. status ok if exit 0. Entries: mode string, uid, gid, size, name (bytes), offset.
Content sha256 via the member offset. Usage: ref.py listfile out.json"""
import json, sys, subprocess, hashlib, os, re
AR = os.environ.get("AR", "ar")
LINE = re.compile(rb"^(.{9}) (\d+)/(\d+)\s+(\d+) (\w{3} [ \d]\d [\d:]{5} \d{4}) (.*) 0x([0-9a-f]+)$")
def run(path):
    p = subprocess.run([AR, "tvO", path], capture_output=True, env=dict(os.environ, LC_ALL="C"))
    rec = dict(rc=p.returncode, stderr=p.stderr.decode("utf-8", "replace").strip().splitlines(), entries=[])
    if p.returncode != 0:
        rec["status"] = "error"; return rec
    data = open(path, "rb").read()
    lines = p.stdout.split(b"\n")
    if lines and lines[-1] == b"": lines.pop()
    merged = []
    for ln in lines:
        if LINE.match(ln) or not merged: merged.append(ln)
        else: merged[-1] += b"\n" + ln
    for ln in merged:
        m = LINE.match(ln)
        if not m:
            rec["status"] = "error"; rec["stderr"].append("unparsable listing line"); return rec
        name = m.group(6); size = int(m.group(4)); off = int(m.group(7), 16)
        body = data[off:off + size]
        rec["entries"].append(dict(name=name.hex(), mode=m.group(1).decode(), uid=int(m.group(2)), gid=int(m.group(3)),
                                   size=size, offset=off, sha256=hashlib.sha256(body).hexdigest() if len(body) == size else None))
    rec["status"] = "ok"
    return rec
lst = [l.rstrip("\n") for l in open(sys.argv[1]) if l.strip()]
import os
out = {os.path.basename(p).rsplit(".", 1)[0]: run(p) for p in lst}
json.dump(out, open(sys.argv[2], "w"), indent=1, sort_keys=True)
print(sum(1 for r in out.values() if r["status"] == "ok"), "ok of", len(out))
