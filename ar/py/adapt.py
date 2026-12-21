#!/usr/bin/env python3
"""Python adapters. Usage: adapt.py <lib> listfile out.json
Record: status ok|error, entries [{name hex, size, mode (int or null), uid, gid, sha256}]."""
import sys, json, hashlib
lib, lst, outp = sys.argv[1:4]
def ent(name, size, data, mode=None, uid=None, gid=None):
    if isinstance(name, str): name = name.encode("utf-8", "surrogateescape")
    return dict(name=name.hex(), size=size, mode=mode, uid=uid, gid=gid, sha256=hashlib.sha256(data).hexdigest() if data is not None else None)
def unix_ar_(p):
    import unix_ar
    a = unix_ar.open(p)
    out = []
    for i in a.infolist():
        n = i.name
        if isinstance(n, str): n = n.encode()
        import io
        b = io.BytesIO(); a.extract(i, b); d = b.getvalue()
        out.append(ent(n, i.size, d, i.perms, i.uid, i.gid))
    return out
def arpy_(p):
    import arpy
    a = arpy.Archive(p)
    out = []
    for m in a:
        h = m.header
        d = m.read()
        out.append(ent(h.name if h.name is not None else b"", h.size, d, getattr(h, "mode", None), getattr(h, "uid", None), getattr(h, "gid", None)))
    a.close()
    return out
def ar_(p):
    import ar
    out = []
    with open(p, "rb") as fh:
        A = ar.Archive(fh)
        for x in A:
            d = A.open(x, 'rb').read()
            out.append(ent(x.name, x.size, d))
    return out
def archivey_(p):
    import archivey
    out = []
    with archivey.open_archive(p) as A:
        for m in A:
            try: d = A.open(m).read()
            except Exception: d = None
            out.append(ent(m.raw_name if m.raw_name is not None else m.name, m.size, d, m.mode, m.uid, m.gid))
    return out
F = {"unix_ar": unix_ar_, "arpy": arpy_, "ar": ar_, "archivey": archivey_}[lib]
res = {}
for p in [l.strip() for l in open(lst) if l.strip()]:
    try: res[p] = dict(status="ok", entries=F(p))
    except Exception as e: res[p] = dict(status="error", error=(type(e).__name__ + ": " + str(e))[:200], entries=[])
json.dump(res, open(outp, "w"), indent=1, sort_keys=True)
