#!/usr/bin/env python3
"""Generate cases.json. S-cases: terminfo source compiled with ncurses tic (bytes are stored, so reruns do not depend
on the local tic). B-cases: compiled entries built byte by byte (layout per term(5)), including malformed ones.
Each case: id, kind, desc, b64."""
import base64, glob, json, os, struct, subprocess, tempfile, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
CAPS = json.load(open(os.path.join(HERE, "caps.json")))
BI = {n: i for i, (n, _) in enumerate(CAPS["bool"])}; NI = {n: i for i, (n, _) in enumerate(CAPS["num"])}; SI = {n: i for i, (n, _) in enumerate(CAPS["str"])}
cases = []
def add(cid, kind, desc, data): cases.append(dict(id=cid, kind=kind, desc=desc, b64=base64.b64encode(data).decode()))

# ---------- S: compiled by tic ----------
SRC = [
 ("minimal entry, one number", "{n}|minimal,\n\tcols#80,\n", False),
 ("booleans only", "{n}|booleans only,\n\tam, bw, xenl, km,\n", False),
 ("no description field (single name)", "{n},\n\tam, cols#80,\n", False),
 ("many aliases", "{n}|alias-one|alias-two|alias-three|alias-four|alias-five|description with spaces,\n\tam, cols#80,\n", False),
 ("description with punctuation", "{n}|vt-ish (rev. 2; 8-bit) w/ meta & colour,\n\tam, cols#80, bel=^G,\n", False),
 ("cols#0", "{n}|zero number,\n\tcols#0, lines#24,\n", False),
 ("cols#32767 (largest 16-bit value)", "{n}|max legacy number,\n\tcols#32767,\n", False),
 ("pairs#32768 (needs 32-bit number format)", "{n}|first 32-bit value,\n\tcolors#256, pairs#32768,\n", False),
 ("pairs#65536, colors#16777216 (direct colour)", "{n}|direct colour,\n\tcolors#16777216, pairs#65536,\n", False),
 ("colors#2147483647", "{n}|int max,\n\tcolors#2147483647,\n", False),
 ("number in hex and octal source syntax", "{n}|radix,\n\tcols#0x50, lines#030,\n", False),
 ("highest standard boolean index", "{n}|last bool,\n\t" + CAPS["bool"][36][0] + ",\n", False),
 ("simple strings with escapes", "{n}|escapes,\n\tbel=^G, clear=\\E[H\\E[2J, cr=\\r, ind=\\n, ht=\\t,\n", False),
 ("escaped comma, colon, caret, backslash, space", "{n}|specials,\n\tcup=\\E[%i%p1%d\\,%p2%dH, smso=\\:\\^\\\\\\s,\n", False),
 ("\\0 in a string (stored as \\200)", "{n}|nul,\n\tsmacs=\\E(0\\0, rmacs=\\E(B,\n", False),
 ("high byte \\377 and \\200 octal escapes", "{n}|high bytes,\n\tsmso=\\377\\200\\201, rmso=\\233m,\n", False),
 ("UTF-8 bytes in acsc", "{n}|utf8 acsc,\n\tacsc=q\\342\\224\\200x\\342\\224\\202,\n", False),
 ("padding delays $<5> and $<2*/>", "{n}|padding,\n\tflash=\\E[?5h$<100/>\\E[?5l, cr=\\r$<2*>,\n", False),
 ("parameterized strings", "{n}|params,\n\tsetaf=\\E[%?%p1%{8}%<%t3%p1%d%e%p1%{16}%<%t9%p1%{8}%-%d%e38;5;%p1%d%;m, cup=\\E[%i%p1%d;%p2%dH,\n", False),
 ("empty string value", "{n}|empty string,\n\tbel=, cr=\\r,\n", False),
 ("long string (900 bytes)", "{n}|long string,\n\tclear=" + "\\E[H" * 225 + ",\n", False),
 ("highest standard string index", "{n}|last string,\n\t" + CAPS["str"][393][0] + "=\\Ez,\n", False),
 ("obsolete termcap-only capabilities", "{n}|termcap leftovers,\n\tOTbs, OTug#1, OTnl=\\n, OTbc=^H,\n", False),
 ("strings at both ends of the table", "{n}|spread,\n\tcbt=\\E[Z, " + CAPS["str"][393][0] + "=\\Ez,\n", False),
 ("cancelled capability via use=", "{n}|cancel,\n\tbel@, cols@, am@, use={n}-base,\n{n}-base|base,\n\tam, cols#80, bel=^G, cr=\\r,\n", False),
 ("use= merges two entries", "{n}|merged,\n\tcols#100, use={n}-a, use={n}-b,\n{n}-a|a,\n\tbel=^G,\n{n}-b|b,\n\tcols#80, cr=\\r, km,\n", False),
 ("extended boolean (XT), -x", "{n}|ext bool,\n\tam, XT,\n", True),
 ("extended number, -x", "{n}|ext number,\n\tcols#80, U8#1,\n", True),
 ("extended number > 32767, -x", "{n}|ext big number,\n\tcols#80, RGB#65536,\n", True),
 ("extended strings Smulx Ss Se Ms, -x", "{n}|ext strings,\n\tbel=^G, Smulx=\\E[4:%p1%dm, Ss=\\E[%p1%d q, Se=\\E[2 q, Ms=\\E]52;%p1%s;%p2%s\\007,\n", True),
 ("all three extended types, -x", "{n}|ext mix,\n\tam, cols#80, bel=^G, XT, AX, U8#1, Tc, Setulc=\\E[58:2::%p1%{65536}%/%d:%p1%{256}%/%{255}%&%d:%p1%{255}%&%d%;m,\n", True),
 ("extended capability with empty string, -x", "{n}|ext empty,\n\tcols#80, E3=,\n", True),
 ("long extended name (30 chars), -x", "{n}|ext long name,\n\tcols#80, abcdefghijklmnopqrstuvwxyz0123=\\Ex,\n", True),
 ("extended names with digits and underscore, -x", "{n}|ext names,\n\tcols#80, kUP5=\\E[1;5A, kDN5=\\E[1;5B, x_y=\\Ex,\n", True),
 ("50 extended strings, -x", "{n}|ext many,\n\tcols#80, " + ", ".join(f"Zz{i:02d}=\\E[{i}~" for i in range(50)) + ",\n", True),
 ("extended only (no standard capabilities), -x", "{n}|ext only,\n\tXT, U8#1, Ss=\\E[%p1%d q,\n", True),
 ("extended capability cancelled via use=, -x", "{n}|ext cancel,\n\tXT@, Ss@, use={n}-base,\n{n}-base|base,\n\tcols#80, XT, Ss=\\E[%p1%d q, Se=\\E[2 q,\n", True),
 ("same extended source compiled without -x", "{n}|ext dropped,\n\tam, cols#80, XT, U8#1, Ss=\\E[%p1%d q,\n", False),
 ("extended number 32-bit file + standard pairs#65536, -x", "{n}|ext 32bit,\n\tcolors#256, pairs#65536, U8#1, RGB#8,\n", True),
 ("xterm-like entry with many capabilities, -x", None, True),
 ("odd names length, odd boolean count", "{n}|abc,\n\tbw,\n", False),
 ("odd names length, even boolean count", "{n}|abcd,\n\tbw, am,\n", False),
 ("even names length, odd boolean count", "{n}|abcde,\n\tbw,\n", False),
 ("even names length, even boolean count", "{n}|abcdef,\n\t" + CAPS["bool"][1][0] + ", " + CAPS["bool"][3][0] + ",\n", False),
]
def tic(src, ext):
    d = tempfile.mkdtemp(prefix="tic-"); f = os.path.join(d, "e.src"); open(f, "w").write(src)
    p = subprocess.run(["tic"] + (["-x"] if ext else []) + ["-o", d, f], capture_output=True, text=True)
    return d, p
for i, (desc, src, ext) in enumerate(SRC, 1):
    n = f"s{i:03d}"
    if src is None:  # xterm-256color from the local database, decompiled and recompiled
        src = subprocess.run(["infocmp", "-x", "-1", "xterm-256color"], capture_output=True, text=True).stdout
        src = "\n".join(l for l in src.split("\n") if not l.startswith("#"))
        first, rest = src.split("\n", 1); src = n + "|xterm-256color recompiled," + "\n" + rest
    d, p = tic(src.replace("{n}", n), ext)
    hit = glob.glob(os.path.join(d, "*", n))
    if not hit: print("tic failed", n, p.stderr[:200]); shutil.rmtree(d); continue
    add(n, "tic -x" if ext else "tic", desc, open(hit[0], "rb").read()); shutil.rmtree(d)

# ---------- B: built byte by byte ----------
NUL = None
def build(names=b"bxxx|built entry", bools=(), nums=(), strs=(), magic=0o432, ext=None, pad=True, names_nul=True,
          hdr=None, trailing=b"", numsize=None, extra_nums=(), bool_bytes=None, raw_strs=None, table=None):
    """bools: names; nums: (name, value); strs: (name, bytes). Values go at their standard index."""
    numsize = numsize or (4 if magic == 0o1036 else 2)
    nb = max([BI[b] for b in bools], default=-1) + 1; bb = bytearray(nb)
    for b in bools: bb[BI[b]] = 1
    if bool_bytes is not None: bb = bytearray(bool_bytes)
    nn = max([NI[k] for k, _ in nums], default=-1) + 1; nv = [-1] * nn
    for k, v in nums: nv[NI[k]] = v
    nv += list(extra_nums)
    ns = max([SI[k] for k, _ in strs], default=-1) + 1; offs = [-1] * ns; tab = bytearray()
    for k, v in strs:
        offs[SI[k]] = len(tab); tab += v + b"\0"
    if raw_strs is not None: offs = raw_strs
    if table is not None: tab = bytearray(table)
    nm = names + (b"\0" if names_nul else b"")
    h = list(hdr) if hdr else [magic, len(nm), len(bb), len(nv), len(offs), len(tab)]
    out = bytearray(struct.pack("<6h", *[x if x < 32768 else x - 65536 for x in h])) + nm + bb
    if pad and len(out) % 2: out += b"\0"
    for v in nv: out += struct.pack("<i" if numsize == 4 else "<h", v)
    for o in offs: out += struct.pack("<h", o)
    out += tab
    if ext is not None:
        if len(out) % 2 and ext.get("pad", True): out += b"\0"
        out += ext_section(**{k: v for k, v in ext.items() if k != "pad"}, numsize=numsize)
    return bytes(out + trailing)
def ext_section(bools=(), nums=(), strs=(), numsize=2, hdr=None, name_offs=None, val_offs=None):
    vals = bytearray(); voffs = []
    for _, v in strs:
        if v is None: voffs.append(-1)
        else: voffs.append(len(vals)); vals += v + b"\0"
    names = bytearray(); noffs = []
    for n in [b for b, _ in bools] + [k for k, _ in nums] + [k for k, _ in strs]:
        noffs.append(len(names)); names += n.encode() + b"\0"
    if name_offs is not None: noffs = name_offs
    if val_offs is not None: voffs = val_offs
    table = vals + names
    h = hdr or [len(bools), len(nums), len(strs), len(strs) + len(noffs), len(table)]
    o = bytearray(struct.pack("<5h", *h))
    o += bytes(v for _, v in bools)
    if len(bools) % 2: o += b"\0"
    for _, v in nums: o += struct.pack("<i" if numsize == 4 else "<h", v)
    for x in voffs + noffs: o += struct.pack("<h", x)
    return bytes(o + table)
BASE = dict(bools=["am", "xenl"], nums=[("cols", 80), ("lines", 24)], strs=[("bel", b"\x07"), ("cr", b"\r"), ("clear", b"\x1b[H\x1b[2J")])
EXT = dict(bools=[("XT", 1)], nums=[("U8", 1)], strs=[("Ss", b"\x1b[%p1%d q"), ("Se", b"\x1b[2 q")])
B = []
B += [("well-formed legacy entry built by hand", build(**BASE)),
      ("well-formed 32-bit entry built by hand", build(**BASE, magic=0o1036)),
      ("well-formed legacy entry with extended section", build(**BASE, ext=EXT)),
      ("well-formed 32-bit entry with extended section", build(**BASE, magic=0o1036, ext=EXT)),
      ("bad magic 0x1234", build(**BASE, magic=0x1234)),
      ("byte-swapped magic (big-endian 0432)", build(**BASE, magic=0x1a01)),
      ("32-bit magic on a body written with 16-bit numbers", build(**BASE, magic=0o1036, numsize=2)),
      ("legacy magic on a body written with 32-bit numbers", build(**BASE, magic=0o432, numsize=4)),
      ("file shorter than the header (8 bytes)", build(**BASE)[:8]),
      ("file cut inside the names section", build(**BASE)[:16]),
      ("file cut inside the string table", build(**BASE)[:-4]),
      ("file cut inside the extended section", build(**BASE, ext=EXT)[:-6]),
      ("one trailing garbage byte after legacy data", build(**BASE, trailing=b"\x01")),
      ("ten trailing zero bytes after legacy data (looks like an empty extended header)", build(**BASE, trailing=b"\0" * 10)),
      ("empty extended section (all counts 0)", build(**BASE, ext=dict())),
      ("string offset beyond the string table", build(names=b"bxxx|off beyond", strs=[("bel", b"\x07")], raw_strs=[-1] * SI["bel"] + [40])),
      ("string offset -2 (cancelled)", build(names=b"bxxx|cancelled str", strs=[("bel", b"\x07"), ("cr", b"\r")], raw_strs=[-1] * SI["bel"] + [-2, 2])),
      ("string offset -3 (other negative)", build(names=b"bxxx|neg str", strs=[("bel", b"\x07"), ("cr", b"\r")], raw_strs=[-1] * SI["bel"] + [-3, 2])),
      ("last string has no NUL terminator", build(names=b"bxxx|no nul", strs=[("bel", b"\x07")], table=b"\x07X")),
      ("two capabilities share one string offset", build(names=b"bxxx|shared", strs=[("bel", b"\x07"), ("cr", b"\r")], raw_strs=[-1] * SI["bel"] + [0, 0])),
      ("string offset into the middle of another string", build(names=b"bxxx|mid", strs=[("clear", b"\x1b[H\x1b[2J")], raw_strs=[-1] * SI["clear"] + [3])),
      ("number 0x8000 in legacy format", build(names=b"bxxx|n8000", nums=[("cols", -32768)])),
      ("number -2 (cancelled) in legacy format", build(names=b"bxxx|nneg2", nums=[("cols", -2), ("lines", 24)])),
      ("number -3 in legacy format", build(names=b"bxxx|nneg3", nums=[("cols", -3), ("lines", 24)])),
      ("number -3 in 32-bit format", build(names=b"bxxx|nneg3w", nums=[("cols", -3), ("lines", 24)], magic=0o1036)),
      ("number 0x80000000 in 32-bit format", build(names=b"bxxx|nmin", nums=[("cols", -2147483648), ("lines", 24)], magic=0o1036)),
      ("number 70000 in 32-bit format", build(names=b"bxxx|n70000", nums=[("cols", 70000)], magic=0o1036)),
      ("boolean byte 2", build(names=b"bxxx|bool2", bool_bytes=[2, 1])),
      ("boolean byte 0xFE (cancelled)", build(names=b"bxxx|boolfe", bool_bytes=[0xFE, 1])),
      ("boolean byte 0xFF", build(names=b"bxxx|boolff", bool_bytes=[0xFF, 1])),
      ("names section without NUL terminator", build(names=b"bxxx|no names nul", names_nul=False, **{k: v for k, v in BASE.items()})),
      ("names size 0", build(names=b"", names_nul=False, **BASE)),
      ("names with embedded high bytes (latin-1)", build(names=b"bxxx|caf\xe9 terminal", **BASE)),
      ("names section 600 bytes", build(names=b"bxxx|" + b"x" * 595, **BASE)),
      ("missing alignment byte (odd names+booleans, no pad)", build(names=b"bxxx|odd", bools=["am"], nums=[("cols", 80)], pad=False)),
      ("alignment byte present although not needed", build(names=b"bxxx|evenpad", bools=["am"], nums=[("cols", 80)], pad=True, trailing=b"") ),
      ("boolean count 50 (more than ncurses knows)", build(names=b"bxxx|many bools", bool_bytes=[1] * 50, nums=[("cols", 80)])),
      ("number count 45 (more than ncurses knows)", build(names=b"bxxx|many nums", nums=[("cols", 80)], extra_nums=[7] * 44)),
      ("string count 500 (more than ncurses knows)", build(names=b"bxxx|many strs", strs=[("bel", b"\x07")], raw_strs=[-1] * SI["bel"] + [0] + [-1] * (499 - SI["bel"]))),
      ("negative boolean count in header", build(names=b"bxxx|negb", bools=["am"], hdr=[0o432, 13, -1, 0, 0, 0])),
      ("string count 32767 with a short file", build(names=b"bxxx|huge", hdr=[0o432, 10, 0, 0, 32767, 0])),
      ("string table size larger than the file", build(names=b"bxxx|bigtab", strs=[("bel", b"\x07")], hdr=[0o432, 13, 0, 0, SI["bel"] + 1, 4000])),
      ("extended section on an odd boundary without padding", build(names=b"bxxx|extodd", strs=[("bel", b"\x07")], ext=dict(EXT, pad=False))),
      ("extended name offset beyond the table", build(**BASE, ext=dict(EXT, name_offs=[0, 3, 200, 6]))),
      ("extended value offset -1 (absent extended string)", build(**BASE, ext=dict(bools=[], nums=[], strs=[("Ss", None), ("Se", b"\x1b[2 q")]))),
      ("duplicate extended names", build(**BASE, ext=dict(bools=[("XT", 1)], nums=[], strs=[("XT", b"\x1b[x")]))),
      ("extended name equal to a standard name (bel)", build(names=b"bxxx|extstd", strs=[("cr", b"\r")], ext=dict(bools=[], nums=[], strs=[("bel", b"\x1b[bell")]))),
      ("extended boolean byte 0", build(**BASE, ext=dict(bools=[("XT", 0), ("AX", 1)], nums=[], strs=[]))),
      ("extended number -1 (absent)", build(**BASE, ext=dict(bools=[], nums=[("U8", -1), ("RGB", 8)], strs=[]))),
      ("extended 32-bit number 100000", build(**BASE, magic=0o1036, ext=dict(bools=[], nums=[("RGB", 100000)], strs=[]))),
]
for i, (desc, data) in enumerate(B, 1): add(f"b{i:03d}", "built", desc, data)
json.dump(cases, open(os.path.join(HERE, "cases.json"), "w"), indent=1)
print(len(cases), "cases")
