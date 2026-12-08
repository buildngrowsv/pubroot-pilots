"""Shared helpers: write a case's changelog bytes; the fields compared."""
import os
FIELDS = ["source", "version", "distribution", "urgency", "maintainer", "date"]
def write_case(d, case):
    p = os.path.join(d, case["id"] + ".changelog")
    if "path" in case:  # real-world sample: copy the fetched file byte for byte
        with open(case["path"], "rb") as s, open(p, "wb") as f: f.write(s.read())
        return p
    data = case["text"].encode("latin-1" if case.get("latin1") else "utf-8", "surrogateescape")
    with open(p, "wb") as f: f.write(data)
    return p
