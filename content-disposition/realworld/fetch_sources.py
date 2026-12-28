#!/usr/bin/env python3
"""Fetch live Content-Disposition headers via HTTP HEAD from pinned public URLs.
Writes hashes/metadata to realworld/sources.tsv and raw cases JSON to tmp_out (deleted after run)."""
import hashlib, json, os, subprocess, sys

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
tmp_cases = sys.argv[1]
tsv_path = os.path.join(root, "realworld", "sources.tsv")
urls = [l.strip() for l in open(os.path.join(root, "realworld", "pins.txt")) if l.strip()]

cases = []
rows = ["id\thost\turl\theader_bytes\tsha256"]
for idx, u in enumerate(urls, 1):
    p = subprocess.run(["curl", "-sIL", "--max-time", "15", u], capture_output=True, text=True)
    cds = [l.split(":", 1)[1].strip() for l in p.stdout.splitlines() if l.lower().startswith("content-disposition:")]
    if not cds:
        continue
    hdr = cds[-1]
    cid = f"W{len(cases)+1:03d}"
    host = u.split("/")[2]
    h = hashlib.sha256(hdr.encode("utf-8")).hexdigest()
    rows.append(f"{cid}\t{host}\t{u}\t{len(hdr.encode('utf-8'))}\t{h}")
    cases.append({"id": cid, "cat": "realworld", "desc": host, "header": hdr})

open(tsv_path, "w").write("\n".join(rows) + "\n")
json.dump(cases, open(tmp_cases, "w"), indent=2)
print(f"Fetched {len(cases)} real-world Content-Disposition headers (hashes in {tsv_path})")
