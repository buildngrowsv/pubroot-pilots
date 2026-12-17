#!/usr/bin/env python3
"""List unique compiled terminfo entries (regular files, deduplicated by SHA-256) under an extracted package tree."""
import hashlib, os, sys
root = sys.argv[1]; seen = set(); rows = []
for d, _, fs in os.walk(root):
    for f in fs:
        p = os.path.join(d, f)
        # compiled entries only: <...>/terminfo/<c>/<name> (skips etc/terminfo/README)
        if os.path.islink(p) or os.path.basename(os.path.dirname(d)) != "terminfo" or len(os.path.basename(d)) > 2: continue
        b = open(p, "rb").read(); h = hashlib.sha256(b).hexdigest()
        if h in seen: continue
        seen.add(h); rows.append((os.path.relpath(p, root), h, len(b)))
print("path\tsha256\tsize")
for r in sorted(rows): print("\t".join(map(str, r)))
