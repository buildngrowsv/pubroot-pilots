#!/usr/bin/env python3
"""Generate fixed synthetic cpio archives into cases/ and write cases.json (id, group, desc).
Headers are written field by field; valid base archives are also cross-checked against GNU cpio output where noted."""
import json, os, struct, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "cases")
MT = 1600000000

def pad(n, a): return (-n) % a

def rec(fmt, name, data=b"", mode=0o100644, ino=1, uid=1000, gid=1000, nlink=1, mtime=MT,
        dev=(0x12, 0x34), rdev=(0, 0), namesize=None, filesize=None, magic=None, check=None, nonhex=None, nopad=False):
    if isinstance(name, str): name = name.encode()
    ns = len(name) + 1 if namesize is None else namesize
    fs = len(data) if filesize is None else filesize
    if fmt in ("newc", "crc"):
        mg = magic or (b"070701" if fmt == "newc" else b"070702")
        ck = (sum(data) & 0xFFFFFFFF) if fmt == "crc" else 0
        if check is not None: ck = check
        vals = [ino, mode, uid, gid, nlink, mtime, fs, dev[0], dev[1], rdev[0], rdev[1], ns, ck]
        h = mg + b"".join(b"%08X" % (v & 0xFFFFFFFF) for v in vals)
        if nonhex: h = h[:nonhex[0]] + nonhex[1] + h[nonhex[0] + 1:]
        body = h + name + b"\0"
        if not nopad: body += b"\0" * pad(len(body), 4)
        body += data
        if not nopad: body += b"\0" * pad(len(data), 4)
        return body
    if fmt == "odc":
        mg = magic or b"070707"
        h = mg + b"%06o%06o%06o%06o%06o%06o%06o%011o%06o%011o" % (
            (dev[0] << 8) | dev[1], ino, mode, uid, gid, nlink, (rdev[0] << 8) | rdev[1], mtime, ns, fs)
        if nonhex: h = h[:nonhex[0]] + nonhex[1] + h[nonhex[0] + 1:]
        return h + name + b"\0" + data
    if fmt in ("binle", "binbe"):
        e = "<" if fmt == "binle" else ">"
        mg = 0o070707
        h = struct.pack(e + "HHHHHHHHHHHHH", mg, (dev[0] << 8) | dev[1], ino, mode, uid, gid, nlink,
                        (rdev[0] << 8) | rdev[1], (mtime >> 16) & 0xFFFF, mtime & 0xFFFF, ns, (fs >> 16) & 0xFFFF, fs & 0xFFFF)
        body = h + name + b"\0"
        body += b"\0" * (len(body) % 2)
        body += data
        body += b"\0" * (len(data) % 2)
        return body
    raise ValueError(fmt)

def trailer(fmt, **kw):
    return rec(fmt, "TRAILER!!!", mode=0, nlink=1, ino=0, uid=0, gid=0, mtime=0, dev=(0, 0), **kw)

def archive(fmt, entries, trail=True, tail=None, concat_blocks=True):
    b = b"".join(entries)
    if trail: b += trailer(fmt)
    if tail is None:
        blk = 512
        b += b"\0" * pad(len(b), blk) if concat_blocks else b""
    else:
        b += tail
    return b

CASES = []
def add(cid, group, desc, data):
    CASES.append(dict(id=cid, group=group, desc=desc))
    open(os.path.join(OUT, cid + ".cpio"), "wb").write(data)

def three(fmt, **kw):
    return archive(fmt, [rec(fmt, "a.txt", b"hi\n", ino=11, **kw),
                         rec(fmt, "d", mode=0o040755, nlink=2, ino=12),
                         rec(fmt, "d/b", b"x\n", ino=13),
                         rec(fmt, "l", b"a.txt", mode=0o120777, ino=14)])

def build():
    shutil.rmtree(OUT, ignore_errors=True); os.makedirs(OUT)
    # A formats and structure
    for i, f in enumerate(["newc", "crc", "odc", "binle", "binbe"]):
        add(f"A0{i+1}", "format", f"four entries plus trailer, {f} format", three(f))
        add(f"A0{i+6}", "format", f"trailer only, {f} format", archive(f, []))
    add("A11", "format", "newc magic replaced by 070703", archive("newc", [rec("newc", "a.txt", b"hi\n", magic=b"070703")]))
    add("A12", "format", "empty file", b"")
    add("A13", "format", "512 zero bytes", b"\0" * 512)
    add("A14", "format", "text file, not cpio", b"hello world\n" * 10)
    add("A15", "format", "newc archive with no trailer", archive("newc", [rec("newc", "a.txt", b"hi\n")], trail=False))
    add("A16", "format", "odc archive with no trailer", archive("odc", [rec("odc", "a.txt", b"hi\n")], trail=False))
    add("A17", "format", "newc archive with no trailer and no block padding", archive("newc", [rec("newc", "a.txt", b"hi\n")], trail=False, tail=b""))
    add("A18", "format", "newc truncated inside the header of the second entry", three("newc")[:130])
    add("A19", "format", "newc truncated inside the data of a.txt", three("newc")[:112])
    add("A20", "format", "newc truncated inside the trailer", (three("newc")[:three("newc").index(b"TRAILER!!!") - 60])[:])
    add("A21", "format", "newc first 8 bytes only", three("newc")[:8])
    add("A22", "format", "newc entry after the trailer", archive("newc", [rec("newc", "a.txt", b"hi\n")]) [:0] + rec("newc", "a.txt", b"hi\n") + trailer("newc") + rec("newc", "late", b"z\n") + b"\0" * 512)
    add("A23", "format", "two newc archives concatenated, each with its trailer", rec("newc", "a.txt", b"hi\n") + trailer("newc") + rec("newc", "b.txt", b"yo\n") + trailer("newc") + b"\0" * 512)
    add("A24", "format", "newc followed by 512 garbage bytes 0x5a after the trailer", rec("newc", "a.txt", b"hi\n") + trailer("newc") + b"\x5a" * 512)
    add("A25", "format", "odc archive whose entries are followed by newc entries", rec("odc", "a.txt", b"hi\n") + trailer("odc") [:0] + rec("newc", "b.txt", b"yo\n") + trailer("newc") + b"\0" * 512)
    # B header fields
    add("B01", "header", "newc non-hex character G in the mode field", archive("newc", [rec("newc", "a.txt", b"hi\n", nonhex=(14, b"G"))]))
    add("B02", "header", "newc lowercase hex digits in all fields", three("newc").replace(b"000081A4", b"000081a4"))
    add("B03", "header", "newc namesize 0", archive("newc", [rec("newc", "a.txt", b"hi\n", namesize=0)]))
    add("B04", "header", "newc namesize 1 (empty name, only the NUL)", archive("newc", [rec("newc", b"", b"hi\n")]))
    add("B05", "header", "newc namesize larger than the bytes present", archive("newc", [rec("newc", "a.txt", b"hi\n", namesize=5000)]))
    add("B06", "header", "newc namesize 4 but name a.txt (name cut short)", archive("newc", [rec("newc", "a.txt", b"hi\n", namesize=4)]))
    add("B07", "header", "newc filesize larger than the bytes present", archive("newc", [rec("newc", "a.txt", b"hi\n", filesize=100000)]))
    add("B08", "header", "newc filesize 0xFFFFFFFF", archive("newc", [rec("newc", "a.txt", b"hi\n", filesize=0xFFFFFFFF)]))
    add("B09", "header", "newc name not NUL-terminated (namesize excludes room for NUL, byte after name is x)", archive("newc", [rec("newc", b"a.txtx", b"hi\n", namesize=6)]))
    add("B10", "header", "newc negative mtime field FFFFFFFF", archive("newc", [rec("newc", "a.txt", b"hi\n", mtime=0xFFFFFFFF)]))
    add("B11", "header", "crc wrong checksum", archive("crc", [rec("crc", "a.txt", b"hi\n", check=1)]))
    add("B12", "header", "crc correct checksum", archive("crc", [rec("crc", "a.txt", b"hi\n")]))
    add("B13", "header", "newc header padding bytes set to 0x5a instead of NUL", archive("newc", [b"070701" + b"%08X" % 1 + b"%08X" % 0o100644 + b"%08X" % 1000 + b"%08X" % 1000 + b"%08X" % 1 + b"%08X" % MT + b"%08X" % 3 + b"%08X" % 0x12 + b"%08X" % 0x34 + b"%08X" % 0 + b"%08X" % 0 + b"%08X" % 6 + b"%08X" % 0 + b"a.txt\0\x5a\x5a" + b"hi\n\0"]))
    add("B14", "header", "odc non-octal digit 9 in the mode field", archive("odc", [rec("odc", "a.txt", b"hi\n", nonhex=(18, b"9"))]))
    add("B15", "header", "odc filesize larger than the bytes present", archive("odc", [rec("odc", "a.txt", b"hi\n", filesize=100000)]))
    add("B16", "header", "newc no padding: fields written but alignment padding omitted", archive("newc", [rec("newc", "abc", b"hi\n", nopad=True)]))
    # C names
    names = [("C01", b"./a.txt", "name with ./ prefix"), ("C02", b"/abs/a.txt", "absolute name"),
             ("C03", b"../esc.txt", "name starting with .."), ("C04", b"d/../a.txt", "name with .. inside"),
             ("C05", b"d//a.txt", "double slash"), ("C06", b"a.txt/", "trailing slash on a regular file"),
             ("C07", b"sp ace", "space in name"), ("C08", b"tab\tx", "tab in name"),
             ("C09", b"nl\nx", "newline in name"), ("C10", b"uni-\xc3\xa9", "UTF-8 name"),
             ("C11", b"bad-\xff\xfe", "invalid UTF-8 name"), ("C12", b"bs\\\\x", "backslash in name"),
             ("C13", b".", "name . (directory)"), ("C14", b"TRAILER!!!x", "name starting with TRAILER!!!"),
             ("C15", b"-", "name -"), ("C16", b"a/./b", "name with /./ inside")]
    for cid, nm, desc in names:
        m = 0o040755 if nm == b"." else 0o100644
        add(cid, "name", desc, archive("newc", [rec("newc", nm, b"" if m == 0o040755 else b"q\n", mode=m)]))
    add("C17", "name", "name of 300 bytes", archive("newc", [rec("newc", b"n" * 300, b"q\n")]))
    add("C18", "name", "duplicate name twice with different content", archive("newc", [rec("newc", "dup", b"one\n", ino=1), rec("newc", "dup", b"two\n", ino=2)]))
    add("C19", "name", "same name as file then as directory", archive("newc", [rec("newc", "x", b"one\n", ino=1), rec("newc", "x", b"", mode=0o040755, ino=2)]))
    # D file types and modes
    types = [("D01", 0o100644, b"q\n", "regular 100644"), ("D02", 0o100755, b"q\n", "executable 100755"),
             ("D03", 0o104644, b"q\n", "setuid 104644"), ("D04", 0o102644, b"q\n", "setgid 102644"),
             ("D05", 0o101644, b"q\n", "sticky 101644"), ("D06", 0o040755, b"", "directory"),
             ("D07", 0o120777, b"target", "symlink"), ("D08", 0o010644, b"", "FIFO"),
             ("D09", 0o020660, b"", "character device"), ("D10", 0o060660, b"", "block device"),
             ("D11", 0o140644, b"", "socket"), ("D12", 0o000644, b"q\n", "mode with no file type bits"),
             ("D13", 0o110644, b"q\n", "unknown file type 0110644"), ("D14", 0o100000, b"q\n", "regular file with permissions 000")]
    for cid, m, data, desc in types:
        rd = (1, 3) if m in (0o020660, 0o060660) else (0, 0)
        add(cid, "type", desc, archive("newc", [rec("newc", "t", data, mode=m, rdev=rd)]))
    add("D15", "type", "symlink with empty target", archive("newc", [rec("newc", "t", b"", mode=0o120777)]))
    add("D16", "type", "symlink whose target contains ..", archive("newc", [rec("newc", "t", b"../../etc/x", mode=0o120777)]))
    add("D17", "type", "directory with size field 3 and data", archive("newc", [rec("newc", "t", b"abc", mode=0o040755)]))
    # E hard links (newc stores earlier links with nlink>1 and size 0; data is on the last link)
    add("E01", "hardlink", "hard link pair: h1 (nlink 2, size 0) then h2 (nlink 2, data), same inode", archive("newc", [rec("newc", "h1", b"", nlink=2, ino=77), rec("newc", "h2", b"data\n", nlink=2, ino=77)]))
    add("E02", "hardlink", "hard link pair in reverse: data on the first entry", archive("newc", [rec("newc", "h1", b"data\n", nlink=2, ino=77), rec("newc", "h2", b"", nlink=2, ino=77)]))
    add("E03", "hardlink", "nlink 2, size 0, no later link with the same inode", archive("newc", [rec("newc", "h1", b"", nlink=2, ino=77)]))
    add("E04", "hardlink", "three links, data on the last", archive("newc", [rec("newc", "h1", b"", nlink=3, ino=77), rec("newc", "h2", b"", nlink=3, ino=77), rec("newc", "h3", b"data\n", nlink=3, ino=77)]))
    add("E05", "hardlink", "odc hard link pair with same inode", archive("odc", [rec("odc", "h1", b"", nlink=2, ino=77), rec("odc", "h2", b"data\n", nlink=2, ino=77)]))
    # F data sizes
    for cid, n in [("F01", 1), ("F02", 2), ("F03", 3), ("F04", 4), ("F05", 5)]:
        add(cid, "size", f"file of {n} bytes (padding to 4-byte boundary)", archive("newc", [rec("newc", "s", bytes(range(65, 65 + n)))]))
    add("F06", "size", "file of 100000 bytes", archive("newc", [rec("newc", "s", bytes((i * 7) % 256 for i in range(100000)))]))
    add("F07", "size", "binary data with NUL bytes", archive("newc", [rec("newc", "s", b"\0\1\0\2\0")]))
    add("F08", "size", "empty regular file", archive("newc", [rec("newc", "s", b"")]))
    add("F09", "size", "name length 1 (single letter)", archive("newc", [rec("newc", "s", b"a")]))
    add("F10", "size", "name length 2", archive("newc", [rec("newc", "st", b"a")]))
    add("F11", "size", "name length 3", archive("newc", [rec("newc", "stu", b"a")]))
    # G uid/gid/mtime extremes
    add("G01", "meta", "uid and gid 0", archive("newc", [rec("newc", "m", b"q\n", uid=0, gid=0)]))
    add("G02", "meta", "uid and gid 0xFFFFFFFF", archive("newc", [rec("newc", "m", b"q\n", uid=0xFFFFFFFF, gid=0xFFFFFFFF)]))
    add("G03", "meta", "mtime 0", archive("newc", [rec("newc", "m", b"q\n", mtime=0)]))
    add("G04", "meta", "mtime 0x7FFFFFFF", archive("newc", [rec("newc", "m", b"q\n", mtime=0x7FFFFFFF)]))
    add("G05", "meta", "inode 0 for a regular file", archive("newc", [rec("newc", "m", b"q\n", ino=0)]))
    add("G06", "meta", "odc mtime beyond 32 bits is impossible; mtime 0o37777777777", archive("odc", [rec("odc", "m", b"q\n", mtime=0o37777777777)]))
    json.dump(CASES, open(os.path.join(HERE, "cases.json"), "w"), indent=1)
    print(len(CASES), "cases")

if __name__ == "__main__":
    build()
