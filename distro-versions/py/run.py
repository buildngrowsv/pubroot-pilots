#!/usr/bin/env python3
"""Python adapters. Usage: run.py cases.json out.json
python-debian: debian.debian_support.Version (NativeVersion: python-apt is not installed, so no apt_pkg fallback).
univers: DebianVersion, RpmVersion, AlpineLinuxVersion (univers.versions).
rpm-vercmp: rpm_vercmp.vercmp on version strings only (rpm cases with no ':' and no '-'; others NA)."""
import json, sys
from debian.debian_support import Version as DebV
from univers.versions import DebianVersion, RpmVersion, AlpineLinuxVersion
from rpm_vercmp import vercmp
def rel(c): return "<" if c < 0 else ">" if c > 0 else "="
def cmp_objs(mk, a, b):
    try:
        x, y = mk(a), mk(b)
    except Exception as e:
        return f"ERR: {type(e).__name__}: {str(e)[:120]}"
    try:
        return "<" if x < y else ">" if x > y else "=" if x == y else "INCOMPARABLE"
    except Exception as e:
        return f"ERR: {type(e).__name__}: {str(e)[:120]}"
def main():
    cases = json.load(open(sys.argv[1])); out = {}
    def put(lib, i, r): out.setdefault(lib, {})[i] = r
    for c in cases:
        a, b, i = c["a"], c["b"], c["id"]
        if c["fam"] == "deb":
            put("python-debian", i, cmp_objs(DebV, a, b))
            put("univers", i, cmp_objs(DebianVersion, a, b))
        elif c["fam"] == "rpm":
            put("univers", i, cmp_objs(RpmVersion, a, b))
            if not any(ch in a + b for ch in ":-"):
                try: put("rpm-vercmp", i, rel(vercmp(a, b)))
                except Exception as e: put("rpm-vercmp", i, f"ERR: {type(e).__name__}: {str(e)[:120]}")
            else: put("rpm-vercmp", i, "NA")
        elif c["fam"] == "apk":
            put("univers", i, cmp_objs(AlpineLinuxVersion, a, b))
    json.dump(out, open(sys.argv[2], "w"), indent=1, sort_keys=True)
if __name__ == "__main__": main()
