#!/usr/bin/env python3
"""Build the real-world case list: copy index files to results/.rw/cases/<id>.idx and write cases json."""
import json, os, shutil
pins = [l.split()[0] for l in open("realworld/pins.txt") if l.strip()]
os.makedirs("results/.rw/cases", exist_ok=True)
cs = []; i = 0
for repo in sorted(pins):
    n = repo.replace("/", "_")
    for v in ("default", "v4", "skip"):
        i += 1; cid = f"W{i:03d}"
        shutil.copyfile(f"results/.rw/idx/{n}.{v}.idx", f"results/.rw/cases/{cid}.idx")
        cs.append(dict(id=cid, group=v, desc=f"{repo} {v}", repo=repo))
json.dump(cs, open("results/.rw/realworld.cases.json", "w"), indent=1)
print(len(cs), "real-world index files")
