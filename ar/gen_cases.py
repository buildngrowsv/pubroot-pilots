#!/usr/bin/env python3
"""Fixed ar cases, written field by field. Output: cases/<id>.a and cases.json."""
import json, os
MAGIC = b"!<arch>\n"
def fld(v, n):
    if isinstance(v, str): v = v.encode("latin1")
    assert len(v) <= n, (v, n)
    return v.ljust(n)
def hdr(name, size, mtime="0", uid="0", gid="0", mode="100644", fmag=b"\x60\n", raw=None):
    if raw is not None: return raw
    return fld(name, 16) + fld(mtime, 12) + fld(uid, 6) + fld(gid, 6) + fld(mode, 8) + fld(str(size) if not isinstance(size, (bytes, str)) else size, 10) + fmag
def mem(name, data, pad=b"\n", **kw):
    """GNU/common member: name stored as given (caller adds '/')."""
    size = kw.pop("size", None)
    stored = len(data) if size is None else size
    return hdr(name, stored, **kw) + data + (pad if len(data) % 2 else b"")
def short(name, data, **kw):
    return mem(name + "/", data, **kw)
def gnu_table(names, odd_pad=b"\n"):
    body = b"".join(n + b"/\n" for n in names)
    return hdr("//", len(body)) + body + (odd_pad if len(body) % 2 else b"")
def gnu_ref(off, data, **kw):
    return mem("/%d" % off, data, **kw)
def bsd(name, data, **kw):
    nb = name if isinstance(name, bytes) else name.encode()
    size = kw.pop("size", None)
    stored = len(nb) + len(data) if size is None else size
    return hdr("#1/%d" % len(nb), stored, **kw) + nb + data + (b"\n" if (len(nb) + len(data)) % 2 else b"")

C = []
def case(cid, desc, body, magic=MAGIC):
    C.append((cid, desc, magic + body if body is not None else magic))

A, B = b"hello\n", b"world!"
# A: structure
case("A01", "empty archive (magic only)", b"")
case("A02", "one short-name member", short("a.txt", A))
case("A03", "three short-name members", short("a.txt", A) + short("b.txt", B) + short("c", b"c"))
case("A04", "empty file (0 bytes)", None, magic=b"")
case("A05", "magic only, 4 bytes", None, magic=b"!<ar")
case("A06", "wrong magic", short("a.txt", A), magic=b"!<arca>\n")
case("A07", "text file, not ar", None, magic=b"hello world, this is not an archive\n")
case("A08", "thin archive magic with one member", short("a.txt", A), magic=b"!<thin>\n")
case("A09", "truncated inside a member header", short("a.txt", A) + hdr("b.txt/", 6)[:30])
case("A10", "truncated inside member data", short("a.txt", A) + hdr("b.txt/", 100) + b"short")
case("A11", "header ends exactly at end of file, no data although size 6", short("a.txt", A) + hdr("b.txt/", 6))
case("A12", "trailing bytes after last member (odd count, 3 bytes)", short("a.txt", A) + b"xyz")
case("A13", "trailing NUL padding block of 8 bytes", short("a.txt", A) + b"\0" * 8)
case("A14", "two archives concatenated", short("a.txt", A) + MAGIC + short("b.txt", B))
case("A15", "member with odd size, last byte missing (no padding)", short("a.txt", A) + hdr("b.txt/", 5) + b"12345")
case("A16", "member with odd size and padding byte 0x00 instead of newline", short("a.txt", b"12345", pad=b"\0") + short("b.txt", B))
case("A17", "member with odd size and padding byte 'X'", short("a.txt", b"12345", pad=b"X") + short("b.txt", B))
case("A18", "duplicate member names", short("a.txt", A) + short("a.txt", B))
case("A19", "magic followed by NUL bytes", b"\0" * 60)
# B: names
case("B01", "GNU long-name table, one long name with spaces", gnu_table([b"long file name with spaces.txt"]) + gnu_ref(0, B))
case("B02", "GNU long-name table, two long names, plus short name", gnu_table([b"this_is_a_very_long_filename_1.txt", b"another very long file name 2.txt"]) + gnu_ref(0, A) + gnu_ref(36, B) + short("a.txt", A))
case("B03", "GNU name of exactly 15 characters", short("abcdefghijklmno", A))
case("B04", "GNU name of exactly 16 characters stored via table", gnu_table([b"abcdefghijklmnop"]) + gnu_ref(0, A))
case("B05", "BSD extended name", bsd("long bsd file name!!", A) + short("short", B))
case("B06", "BSD extended name with odd total length", bsd("bsdname", b"1234"))
case("B07", "BSD name length 0 (#1/0)", hdr("#1/0", 3) + b"abc" + b"\n")
case("B08", "BSD name length larger than member size", hdr("#1/40", 10) + b"0123456789")
case("B09", "BSD name length not a number (#1/x)", hdr("#1/x", 6) + A)
case("B10", "GNU long-name offset beyond end of table", gnu_table([b"long file name.txt"]) + gnu_ref(500, A))
case("B11", "GNU long-name reference without a table", gnu_ref(0, A))
case("B12", "GNU long-name offset pointing into the middle of a name", gnu_table([b"long file name.txt"]) + gnu_ref(5, A))
case("B13", "name with trailing slash stored as directory-like 'dir/'", mem("dir//", A))
case("B14", "name without trailing slash, space padded (System V style)", mem("plain", A))
case("B15", "UTF-8 name", short("caf\u00e9".encode().decode("latin1"), A))
case("B16", "invalid UTF-8 name", mem(b"bad-\xff\xfe/", A))
case("B17", "name starting with '/' but not a number", mem("/abc", A))
case("B18", "name '/' only (GNU symbol table marker) with data", mem("/", b"\0\0\0\0"))
case("B19", "GNU long name containing a slash (path)", gnu_table([b"dir/sub/long file name.txt"]) + gnu_ref(0, A))
case("B20", "BSD extended name containing a slash", bsd("dir/bsd long name.txt", A))
case("B21", "name with leading spaces", mem("  lead/", A))
case("B22", "empty name (16 spaces)", mem("", A))
case("B23", "GNU long-name table with BSD-style terminator (NUL) instead of /\\n", hdr("//", 20) + b"long file name.txt\0\0" + gnu_ref(0, A))
case("B24", "GNU long-name table placed after the members", gnu_ref(0, A) + gnu_table([b"long file name.txt"]))
# C: metadata fields
case("C01", "blank mtime, uid, gid (spaces)", short("a.txt", A, mtime="", uid="", gid=""))
case("C02", "blank mode", short("a.txt", A, mode=""))
case("C03", "non-numeric mtime", short("a.txt", A, mtime="12x4"))
case("C04", "non-octal mode (contains 9)", short("a.txt", A, mode="1009"))
case("C05", "mode in decimal-looking large value 100644", short("a.txt", A, mode="100644"))
case("C06", "mode 000644 (no file type bits)", short("a.txt", A, mode="644"))
case("C07", "executable mode 100755", short("a.txt", A, mode="100755"))
case("C08", "uid and gid 0", short("a.txt", A, uid="0", gid="0"))
case("C09", "large uid 4294967295 (does not fit in 6 characters) written as -1", short("a.txt", A, uid="-1"))
case("C10", "mtime 0", short("a.txt", A, mtime="0"))
case("C11", "mtime 2147483647", short("a.txt", A, mtime="2147483647"))
case("C12", "negative mtime -1", short("a.txt", A, mtime="-1"))
case("C13", "non-numeric size", short("a.txt", A, size="6x"))
case("C14", "negative size", short("a.txt", A, size="-6"))
case("C15", "wrong header terminator (newline missing)", short("a.txt", A, fmag=b"\x60\0"))
case("C16", "wrong header terminator (backtick missing)", short("a.txt", A, fmag=b" \n"))
case("C17", "header terminator both wrong", short("a.txt", A, fmag=b"xx"))
case("C18", "mtime in octal-looking form with leading zeros", short("a.txt", A, mtime="0000123"))
case("C19", "size field with leading spaces", short("a.txt", A, size="         6"))
case("C20", "uid field with trailing spaces and leading digit", short("a.txt", A, uid="12    "))
# D: sizes and content
case("D01", "size 1 (odd), padded", short("a", b"x") + short("b.txt", B))
case("D02", "size 2 (even)", short("a", b"xy") + short("b.txt", B))
case("D03", "binary content with NUL bytes", short("bin", bytes(range(256))))
case("D04", "content of 100000 bytes", short("big", b"z" * 100000))
case("D05", "size larger than remaining data, last member", hdr("a.txt/", 1000) + A)
case("D06", "size 0 member followed by another", short("empty", b"") + short("b.txt", B))
case("D07", "member whose data contains an ar header", short("a.txt", hdr("inner/", 0)) + short("b.txt", B))
case("D08", "newline-only content", short("nl", b"\n\n"))
# E: special members
import struct
sym = struct.pack(">I", 1) + struct.pack(">I", 0) + b"foo\0"
case("E01", "GNU symbol table '/' followed by one object member", mem("/", sym) + short("f.o", A))
symbsd = b"__.SYMDEF".ljust(0)
case("E02", "BSD symbol table '__.SYMDEF'", short("__.SYMDEF", sym) + short("f.o", A))
case("E03", "GNU symbol table '/SYM64/'", mem("/SYM64/", sym) + short("f.o", A))
case("E04", "member named '/' with empty content", mem("/", b"") + short("a.txt", A))
# F: .deb style
case("F01", "Debian package layout: debian-binary, control.tar.xz, data.tar.xz", short("debian-binary", b"2.0\n") + short("control.tar.xz", b"\xfd7zXZ\x00" + b"c" * 11) + short("data.tar.xz", b"\xfd7zXZ\x00" + b"d" * 20))
case("F02", "Debian package with long member name in data", short("debian-binary", b"2.0\n") + gnu_table([b"data.tar.xz"]) + gnu_ref(0, b"d" * 5))

os.makedirs("cases", exist_ok=True)
for f in os.listdir("cases"): os.remove(os.path.join("cases", f))
out = []
for cid, desc, data in C:
    open(f"cases/{cid}.a", "wb").write(data)
    out.append(dict(id=cid, group=cid[0], desc=desc))
json.dump(out, open("cases.json", "w"), indent=1)
print(len(out), "cases")
