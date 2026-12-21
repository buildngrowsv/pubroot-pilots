#!/usr/bin/env python3
"""Reference: GNU cpio 2.15. Usage: ref.py <cases.json> <cases dir> <out.json> [cpio binary]
For each archive: `cpio -itv --numeric-uid-gid` (listing) and extraction with `cpio -i -d --quiet --no-absolute-filenames`
inside a fresh directory nested two levels down, so that names with .. stay inside the sandbox.
status ok if the listing exits 0; entries from the listing: name (hex), mode string, nlink, uid, gid, size, linkname (hex or null).
extracted: map of path (hex) -> {type, mode, size, sha256 or linkname, hardlink group}."""
import json, os, re, stat as S, subprocess, sys, tempfile, shutil, hashlib
cases = json.load(open(sys.argv[1])); cdir = os.path.abspath(sys.argv[2])
CPIO = sys.argv[4] if len(sys.argv) > 4 else os.environ.get("CPIO", "cpio")
LINE = re.compile(rb"^(\S{10})\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+(?:,\s*\d+)?)\s+(\S+\s+\d+\s+[\d:]+)\s(.*)$", re.S)
def errs(b):
    return [e for e in b.decode(errors="replace").split("\n") if e and not re.search(r"\d+ blocks?$", e)][:3]
out = {}
for c in cases:
    arc = os.path.join(cdir, c["id"] + ".cpio")
    env = dict(os.environ, LC_ALL="C", TZ="UTC")
    p = subprocess.run([CPIO, "-itv", "--numeric-uid-gid"], stdin=open(arc, "rb"), capture_output=True, env=env, timeout=60)
    rec = dict(rc=p.returncode, stderr=errs(p.stderr), entries=[])
    bad = None
    chunks = []
    for ln in p.stdout.split(b"\n"):
        if not ln: continue
        if LINE.match(ln) or not chunks: chunks.append(ln)
        else: chunks[-1] += b"\n" + ln
    for chunk in chunks:
        m = LINE.match(chunk)
        if not m: bad = "unparsable listing line"; break
        name = m.group(7); link = None
        if m.group(1).startswith(b"l") and b" -> " in name:
            name, link = name.split(b" -> ", 1)
        rec["entries"].append(dict(name=name.hex(), mode=m.group(1).decode(), nlink=int(m.group(2)), uid=int(m.group(3)),
                                   gid=int(m.group(4)), size=m.group(5).decode().replace(" ", ""), link=link.hex() if link is not None else None))
    sb = tempfile.mkdtemp(prefix="cpioref-")
    inner = os.path.join(sb, "a", "b"); os.makedirs(inner)
    q = subprocess.run([CPIO, "-i", "-d", "--quiet", "--no-absolute-filenames"], stdin=open(arc, "rb"), capture_output=True, env=env, cwd=inner, timeout=60)
    ext = {}; inodes = {}
    for root, dirs, files in os.walk(sb, followlinks=False):
        for n in dirs + files:
            fp = os.path.join(root, n); st = os.lstat(fp)
            rel = os.fsencode(os.path.relpath(fp, inner))
            if S.S_ISDIR(st.st_mode) and (rel in (b"a", b"a/b") or rel.startswith(b"..")): continue
            t = "l" if S.S_ISLNK(st.st_mode) else "d" if S.S_ISDIR(st.st_mode) else "f" if S.S_ISREG(st.st_mode) else "o"
            e = dict(type=t, mode="%o" % (st.st_mode & 0o7777), outside=rel.startswith(b".."))
            if t == "f":
                try: e["sha256"] = hashlib.sha256(open(fp, "rb").read()).hexdigest()
                except PermissionError: e["sha256"] = "unreadable"
                e["size"] = st.st_size
                if st.st_nlink > 1: e["hardlink_group"] = inodes.setdefault((st.st_dev, st.st_ino), len(inodes))
            if t == "l": e["link"] = os.fsencode(os.readlink(fp)).hex()
            ext[rel.hex()] = e
    shutil.rmtree(sb, ignore_errors=True)
    rec["extract_rc"] = q.returncode
    rec["extract_stderr"] = errs(q.stderr)
    rec["extracted"] = ext
    if bad: rec.update(status="error", stderr=rec["stderr"] + [bad])
    else: rec["status"] = "ok" if p.returncode == 0 else "error"
    out[c["id"]] = rec
json.dump(out, open(sys.argv[3], "w"), indent=0, sort_keys=True)
print(sum(1 for r in out.values() if r["status"] == "ok"), "ok of", len(out))
