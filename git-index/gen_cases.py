#!/usr/bin/env python3
"""Generate the fixed synthetic git index files into cases/ and write cases.json (id, group, description)."""
import hashlib, json, os, struct, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "cases")

def varint(n):
    out = [n & 0x7f]; n >>= 7
    while n:
        n -= 1; out.insert(0, 0x80 | (n & 0x7f)); n >>= 7
    return bytes(out)

def oid(s): return hashlib.sha1(s if isinstance(s, bytes) else s.encode()).digest()

def entry(path, mode=0o100644, sha=None, stage=0, version=2, prev=b"", ext=None, assume=False,
          namelen=None, pad=None, padbyte=0, extflag=False, strip=None, stat=None):
    if isinstance(path, str): path = path.encode()
    sha = sha if sha is not None else oid(path)
    flags = (0x8000 if assume else 0) | (stage << 12)
    if ext is not None or extflag: flags |= 0x4000
    nl = len(path) if namelen is None else namelen
    flags |= min(nl, 0xFFF)
    st = stat or (1, 2, 3, 4, 5, 6)
    b = struct.pack(">6I", *st) + struct.pack(">4I", mode, 7, 8, 9) + sha + struct.pack(">H", flags)
    if ext is not None or extflag: b += struct.pack(">H", ext or 0)
    if version == 4:
        if strip is None:
            common = 0
            while common < len(prev) and common < len(path) and prev[common] == path[common]: common += 1
            strip = len(prev) - common
        b += varint(strip) + path[len(prev) - strip:] + b"\0"
    else:
        b += path + b"\0"
        n = (8 - (len(b) % 8)) % 8
        if pad is None: b += bytes([padbyte]) * n
        else: b += bytes([padbyte]) * pad
    return b

def index(entries, version=2, count=None, exts=b"", sig=b"DIRC", bad_sum=False, trailer=None):
    body = sig + struct.pack(">II", version, len(entries) if count is None else count) + b"".join(entries) + exts
    s = hashlib.sha1(body).digest() if trailer is None else trailer
    if bad_sum: s = bytes(20)
    return body + s

def ext(sig, data): return sig + struct.pack(">I", len(data)) + data

CASES = []
def add(cid, group, desc, data):
    CASES.append(dict(id=cid, group=group, desc=desc)); open(os.path.join(OUT, cid + ".idx"), "wb").write(data)

def ents(paths, version=2, **kw):
    out = []; prev = b""
    for p in paths:
        pb = p if isinstance(p, bytes) else p.encode()
        out.append(entry(pb, version=version, prev=prev, **kw)); prev = pb
    return out

def build():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    P3 = ["a.txt", "d/b.txt", "d/c.txt"]
    # A. versions and headers
    add("A01", "header", "empty index, version 2", index([]))
    add("A02", "header", "empty index, version 3", index([], version=3))
    add("A03", "header", "empty index, version 4", index([], version=4))
    for v in (2, 3, 4):
        add(f"A0{v+2}", "header", f"three entries, version {v}", index(ents(P3, v), version=v))
    add("A07", "header", "one entry, version 2", index(ents(["a.txt"])))
    add("A08", "header", "version 1 (removed in git 2.x?)", index(ents(P3), version=1))
    add("A09", "header", "version 5", index(ents(P3), version=5))
    add("A10", "header", "version 0", index(ents(P3), version=0))
    add("A11", "header", "bad signature DIRD", index(ents(P3), sig=b"DIRD"))
    add("A12", "header", "wrong checksum", index(ents(P3), bad_sum=True))
    add("A13", "header", "checksum replaced by zero-length? truncated checksum (last 20 bytes missing)", index(ents(P3))[:-20])
    add("A14", "header", "truncated inside the second entry", index(ents(P3))[:80])
    add("A15", "header", "truncated header (8 bytes)", index(ents(P3))[:8])
    add("A16", "header", "empty file", b"")
    add("A17", "header", "header entry count 2 but 3 entries present", index(ents(P3), count=2))
    add("A18", "header", "header entry count 4 but 3 entries present", index(ents(P3), count=4))
    add("A19", "header", "header entry count 0 but 3 entries present", index(ents(P3), count=0))
    add("A20", "header", "4 extra zero bytes between entries and checksum", index(ents(P3), exts=b"\0\0\0\0"))
    add("A21", "header", "1 extra garbage byte before checksum", index(ents(P3), exts=b"x"))
    add("A22", "header", "20 extra bytes after checksum", index(ents(P3)) + bytes(20))
    # B. modes
    for i, (m, nm) in enumerate([(0o100644, "regular 100644"), (0o100755, "executable 100755"), (0o120000, "symlink 120000"),
                                 (0o160000, "gitlink 160000"), (0o100664, "regular 100664 (non-canonical permission)"),
                                 (0o100600, "regular 100600"), (0o040000, "directory mode 040000"), (0o000000, "mode 0"),
                                 (0o100777, "regular 100777"), (0o140000, "object type 6 (invalid)")]):
        add(f"B{i+1:02d}", "mode", nm, index([entry("m", mode=m)]))
    # C. stages
    add("C01", "stage", "conflict: stages 1, 2, 3 of one path", index([entry("f", stage=s, sha=oid(f"s{s}")) for s in (1, 2, 3)]))
    add("C02", "stage", "conflict: stages 2 and 3 only", index([entry("f", stage=s, sha=oid(f"s{s}")) for s in (2, 3)]))
    add("C03", "stage", "conflict: stage 1 only", index([entry("f", stage=1)]))
    add("C04", "stage", "stage 0 entry followed by stages 1-3 of the same path", index([entry("f")] + [entry("f", stage=s, sha=oid(f"s{s}")) for s in (1, 2, 3)]))
    add("C05", "stage", "stages in wrong order: 3, 2, 1", index([entry("f", stage=s, sha=oid(f"s{s}")) for s in (3, 2, 1)]))
    add("C06", "stage", "conflict entries for two paths interleaved by path", index([entry("a", stage=1, sha=oid("a1")), entry("a", stage=2, sha=oid("a2")), entry("b", stage=1, sha=oid("b1")), entry("b", stage=3, sha=oid("b3"))]))
    add("C07", "stage", "duplicate stage 0 entries with the same path", index([entry("f", sha=oid("x")), entry("f", sha=oid("y"))]))
    # D. flags
    add("D01", "flags", "assume-valid bit set, version 2", index([entry("a.txt", assume=True)]))
    add("D02", "flags", "version 3, skip-worktree", index([entry("a.txt", version=3, ext=0x4000)], version=3))
    add("D03", "flags", "version 3, intent-to-add", index([entry("a.txt", version=3, ext=0x2000)], version=3))
    add("D04", "flags", "version 3, skip-worktree and intent-to-add", index([entry("a.txt", version=3, ext=0x6000)], version=3))
    add("D05", "flags", "version 3, extended flag set, extended flags zero", index([entry("a.txt", version=3, extflag=True)], version=3))
    add("D06", "flags", "version 2, extended flag set (forbidden in v2)", index([entry("a.txt", ext=0x4000)]))
    add("D07", "flags", "version 3, reserved bit 0x8000 in extended flags", index([entry("a.txt", version=3, ext=0x8000)], version=3))
    add("D08", "flags", "version 3, reserved low bit 0x0001 in extended flags", index([entry("a.txt", version=3, ext=0x0001)], version=3))
    add("D09", "flags", "version 4, skip-worktree", index([entry("a.txt", version=4, ext=0x4000)], version=4))
    add("D10", "flags", "version 4, intent-to-add", index([entry("a.txt", version=4, ext=0x2000)], version=4))
    add("D11", "flags", "sparse directory entry: mode 040000, skip-worktree, path ends in '/'", index([entry("vendor/", mode=0o040000, version=3, ext=0x4000)], version=3))
    # E. names
    names = [("space in name", "a b.txt"), ("tab in name", "a\tb.txt"), ("newline in name", "a\nb.txt"),
             ("non-ASCII UTF-8 name", "caf\u00e9.txt"), ("invalid UTF-8 name (latin-1 0xE9)", b"caf\xe9.txt"),
             ("name starting with '-'", "-dash"), ("name '.gitignore'", ".gitignore"), ("backslash in name", b"a\\b"),
             ("double slash", "a//b"), ("leading './'", "./a"), ("name '.git'", ".git"), ("name '.git/config'", ".git/config"),
             ("name '.GIT/config'", ".GIT/config"), ("name '.git.' ", ".git."), ("component '..'", "a/../b"),
             ("leading '/'", "/abs"), ("trailing '/'", "dir/"), ("empty name", ""), ("name '.'", "."),
             ("component '.git ' (trailing space)", ".git /x"), ("name '.git\\config'", ".git\\config"),
             ("component '.Git'", "d/.Git/x"), ("colon in name", "a:b"), ("quote in name", 'a"b')]
    for i, (d, n) in enumerate(names):
        if isinstance(n, str): n = n.encode("latin-1")
        add(f"E{i+1:02d}", "name", d, index([entry(n)]))
    long1 = "a" * 0xFFE; long2 = "b" * 0xFFF; long3 = "c" * 5000
    add("E25", "name", "name of 4094 bytes (0xFFE)", index([entry(long1)]))
    add("E26", "name", "name of 4095 bytes (0xFFF, length field saturates)", index([entry(long2)]))
    add("E27", "name", "name of 5000 bytes", index([entry(long3)]))
    add("E28", "name", "name length field says 3 but name is 5 bytes", index([entry("abcde", namelen=3)]))
    add("E29", "name", "name length field says 7 but name is 5 bytes", index([entry("abcde", namelen=7)]))
    add("E30", "name", "name length field 0 for a 5-byte name", index([entry("abcde", namelen=0)]))
    # F. padding
    add("F01", "padding", "no NUL padding after the name (entry not aligned)", index([entry("abc", pad=0)]))
    add("F02", "padding", "padding byte is nonzero", index([entry("a.txt", padbyte=1)]))
    add("F03", "padding", "one extra NUL of padding (8 more bytes)", index([entry("a.txt", pad=8 + (8 - ((62 + 6) % 8)))]))
    add("F04", "padding", "name not NUL terminated (padding replaced by 'x' and no terminator)", index([entry("abc", pad=3, padbyte=ord("x"))[:-4] + b"xyyy"]) )
    # G. ordering
    add("G01", "order", "entries out of order: d/b.txt before a.txt", index([entry("d/b.txt"), entry("a.txt")]))
    add("G02", "order", "byte order: 'Z' (0x5A) before 'a' (0x61)", index(ents(["Z", "a"])))
    add("G03", "order", "byte order reversed: 'a' before 'Z'", index(ents(["a", "Z"])))
    add("G04", "order", "directory vs flat: 'd.x' (0x2E) vs 'd/x' (0x2F)", index(ents(["d.x", "d/x"])))
    add("G05", "order", "directory vs flat reversed", index(ents(["d/x", "d.x"])))
    add("G06", "order", "'d/x' vs 'd-x' (0x2D)", index(ents(["d-x", "d/x"])))
    add("G07", "order", "prefix: 'd' before 'd/x'", index(ents(["d", "d/x"])))
    # H. version 4 prefix compression
    V4 = ["dir/alpha.txt", "dir/alphabet.txt", "dir/beta.txt", "dir2/x", "e"]
    add("H01", "v4", "version 4, five entries with shared prefixes", index(ents(V4, 4), version=4))
    add("H02", "v4", "version 4, strip count larger than the previous name", index([entry("abc", version=4), entry("abd", version=4, prev=b"abc", strip=10)], version=4))
    add("H03", "v4", "version 4, strip count 0 everywhere (no compression)", index([entry("abc", version=4), entry("abd", version=4, prev=b"abc", strip=0)], version=4))
    add("H04", "v4", "version 4, long shared prefix (names of 300 bytes)", index(ents(["p" * 290 + "a", "p" * 290 + "b", "p" * 290 + "c"], 4), version=4))
    add("H05", "v4", "version 4, entries out of order", index([entry("d/b.txt", version=4), entry("a.txt", version=4, prev=b"d/b.txt")], version=4))
    add("H06", "v4", "version 4, conflict stages of one path", index([entry("f", version=4, stage=s, sha=oid(f"s{s}"), prev=(b"" if s == 1 else b"f")) for s in (1, 2, 3)], version=4))
    add("H07", "v4", "version 4, name of 5000 bytes", index([entry("c" * 5000, version=4)], version=4))
    add("H08", "v4", "version 4 data labelled as version 2", index(ents(V4, 4), version=2))
    # I. extensions
    tree = b"\0" + b"3 1\n" + oid("root") + b"d\0" + b"2 0\n" + oid("d")
    add("I01", "extension", "TREE cache-tree extension", index(ents(P3), exts=ext(b"TREE", tree)))
    add("I02", "extension", "TREE cache-tree with invalid root (-1)", index(ents(P3), exts=ext(b"TREE", b"\0-1 0\n")))
    reuc = b"f\0" + b"100644\0100644\0100644\0" + oid("s1") + oid("s2") + oid("s3")
    add("I03", "extension", "REUC resolve-undo extension", index(ents(P3), exts=ext(b"REUC", reuc)))
    add("I04", "extension", "unknown optional extension 'ZZZZ'", index(ents(P3), exts=ext(b"ZZZZ", b"abc")))
    add("I05", "extension", "unknown mandatory extension 'zzzz'", index(ents(P3), exts=ext(b"zzzz", b"abc")))
    add("I06", "extension", "extension size larger than remaining data", index(ents(P3), exts=b"TREE" + struct.pack(">I", 500) + b"abc"))
    add("I07", "extension", "two extensions: TREE then REUC", index(ents(P3), exts=ext(b"TREE", tree) + ext(b"REUC", reuc)))
    add("I08", "extension", "UNTR untracked-cache extension with empty data", index(ents(P3), exts=ext(b"UNTR", b"")))
    add("I09", "extension", "sdir sparse-directory extension (empty)", index(ents(P3), exts=ext(b"sdir", b"")))
    add("I10", "extension", "extension signature starting with a digit '1ABC'", index(ents(P3), exts=ext(b"1ABC", b"abc")))
    add("I11", "extension", "TREE extension with garbage content", index(ents(P3), exts=ext(b"TREE", b"\xff\xfe\xfd")))
    add("I12", "extension", "version 4 with TREE extension", index(ents(P3, 4), version=4, exts=ext(b"TREE", tree)))
    # J. split index and real git-written indexes with extensions
    work = os.path.join(HERE, "results", ".gen")
    shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
    env = dict(os.environ, LC_ALL="C", GIT_CONFIG_NOSYSTEM="1", HOME=work)
    def g(*a, **kw): subprocess.run(["git", "-c", "user.name=pilot", "-c", "user.email=pilot@example.invalid"] + list(a), cwd=work, env=env, check=True, capture_output=True, **kw)
    g("init", "-q")
    for p in P3 + ["d/e/f.txt"]:
        os.makedirs(os.path.dirname(os.path.join(work, p)) or work, exist_ok=True); open(os.path.join(work, p), "w").write(p + "\n")
    os.symlink("a.txt", os.path.join(work, "link"))
    g("add", "-A"); g("commit", "-qm", "c")
    g("write-tree")
    add("J01", "git-written", "written by git 2.47: git add + commit + write-tree (TREE extension)", open(os.path.join(work, ".git/index"), "rb").read())
    g("update-index", "--skip-worktree", "a.txt"); g("update-index", "--index-version", "3")
    add("J02", "git-written", "written by git: skip-worktree on a.txt, version 3", open(os.path.join(work, ".git/index"), "rb").read())
    g("update-index", "--no-skip-worktree", "a.txt"); g("update-index", "--index-version", "4")
    open(os.path.join(work, "later.txt"), "w").write("x"); g("add", "-N", "later.txt")
    add("J03", "git-written", "written by git: intent-to-add later.txt, version 4", open(os.path.join(work, ".git/index"), "rb").read())
    g("add", "later.txt"); g("update-index", "--split-index")
    add("J04", "git-written", "written by git: split index (link extension), index file only", open(os.path.join(work, ".git/index"), "rb").read())
    shared = [f for f in os.listdir(os.path.join(work, ".git")) if f.startswith("sharedindex.")]
    add("J05", "git-written", "written by git: the shared index file of the split index", open(os.path.join(work, ".git", shared[0]), "rb").read())
    g("update-index", "--no-split-index"); g("config", "core.untrackedCache", "true"); g("update-index", "--untracked-cache"); g("status", "--porcelain")
    add("J06", "git-written", "written by git: with untracked cache (UNTR extension)", open(os.path.join(work, ".git/index"), "rb").read())
    shutil.rmtree(work)

    json.dump(CASES, open(os.path.join(HERE, "cases.json"), "w"), indent=1)
    print(len(CASES), "cases")

if __name__ == "__main__": build()
