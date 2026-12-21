#!/usr/bin/env python3
"""Python adapters. Usage: adapt.py <pycpio|archivey|fs_explorer> <listfile> <outfile>
Each entry: name (hex bytes), mode (int including type bits, or null), size (int or null), uid, gid, nlink,
sha256 of file data (regular files, or null), link (hex bytes of symlink target, or null), type (letter or null)."""
import sys, json, hashlib, logging, io, os, contextlib
logging.disable(logging.CRITICAL)
lib, lst, outp = sys.argv[1], sys.argv[2], sys.argv[3]
files = [l.strip() for l in open(lst) if l.strip()]

def hb(x):
    if x is None: return None
    if isinstance(x, str): x = x.encode("utf-8", "surrogateescape")
    return bytes(x).hex()

def r_pycpio(f):
    import pycpio
    p = pycpio.PyCPIO()
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        p.read_cpio_file(f)
    ents = []
    for k, e in p.entries.items():
        h = e.header
        mode = int(h.mode, 16)
        t = "l" if (mode & 0o170000) == 0o120000 else "f" if (mode & 0o170000) == 0o100000 else None
        ents.append(dict(name=hb(h.name), mode=mode, size=int(h.filesize, 16), uid=int(h.uid, 16), gid=int(h.gid, 16),
                         nlink=int(h.nlink, 16), sha256=hashlib.sha256(e.data).hexdigest() if t == "f" else None,
                         link=hb(e.data) if t == "l" else None))
    if not ents and "ERROR" in err.getvalue():
        return dict(status="error", error=err.getvalue().strip().split("\n")[-1][-160:], entries=[])
    return dict(status="ok", entries=ents)

def r_archivey(f):
    import archivey
    ents = []
    with archivey.open_archive(f) as a:
        for m in a.members():
            t = str(m.type.value) if hasattr(m.type, "value") else str(m.type)
            sha = None
            if m.is_file:
                sha = hashlib.sha256(a.read(m) if hasattr(a, "read") else m.read()).hexdigest()
            nm = m.raw_name if getattr(m, "raw_name", None) is not None else m.name
            ents.append(dict(name=hb(nm), mode=m.mode, size=m.size, uid=m.uid, gid=m.gid, nlink=None, sha256=sha,
                             link=hb(m.link_target) if m.link_target is not None else None, type=t))
    return dict(status="ok", entries=ents)

def r_fsx(f):
    import fs_explorer
    ents = []
    for e in fs_explorer.iter_entries(f):
        if e.error: raise RuntimeError(str(e.error))
        ents.append(dict(name=hb(e.path), mode=e.mode, size=e.size, uid=e.uid, gid=e.gid, nlink=e.nlink, sha256=None,
                         link=hb(e.link_target) if e.link_target is not None else None, type=str(e.type.value)))
    return dict(status="ok", entries=ents)

R = dict(pycpio=r_pycpio, archivey=r_archivey, fs_explorer=r_fsx)[lib]
out = {}
for f in files:
    try: out[f] = R(f)
    except BaseException as e:
        if isinstance(e, KeyboardInterrupt): raise
        out[f] = dict(status="crash" if isinstance(e, (SystemExit,)) else "error", error=(type(e).__name__ + ": " + str(e))[:200], entries=[])
json.dump(out, open(outp, "w"))
