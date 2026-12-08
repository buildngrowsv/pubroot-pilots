"""Shared: write a case file; the queries every adapter answers."""
import os
STRINGS = ["Type", "Name", "GenericName", "Comment", "Icon", "Exec"]
BOOLS = ["Terminal", "NoDisplay", "Hidden"]
LISTS = ["Categories", "MimeType"]
LOCALES = ["de_DE", "sr_RS@latin"]   # localized Name is queried for each
def write_case(d, case):
    p = os.path.join(d, case["id"] + ".desktop")
    if "path" in case:
        with open(case["path"], "rb") as s, open(p, "wb") as f: f.write(s.read())
        return p
    with open(p, "wb") as f: f.write(case["text"].encode("latin-1" if case.get("latin1") else "utf-8"))
    return p
