#!/usr/bin/env python3
import hashlib, os
pins = dict(l.split() for l in open("realworld/pins.txt") if l.strip())
print("repo\tcommit\tvariant\tsha256\tsize")
for repo in sorted(pins):
    n = repo.replace("/", "_")
    for v in ("default", "v4", "skip"):
        p = f"results/.rw/idx/{n}.{v}.idx"; b = open(p, "rb").read()
        print(f"{repo}\t{pins[repo]}\t{v}\t{hashlib.sha256(b).hexdigest()}\t{len(b)}")
