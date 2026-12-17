#!/usr/bin/env python3
"""Reference: ncurses 6.5 libtinfo.so.6.
Primary: _nc_read_file_entry(path, TERMTYPE2*), the reader that setupterm() itself uses (exported by libtinfo), so
hardcopy and generic entries, which setupterm() refuses by design, are read too. Names = term_names split on '|';
booleans equal to 1 (TRUE); numbers >= 0 (negative values, including -1 absent and -2 cancelled, are not valid, as
tigetnum() treats them); strings other than NULL (absent)
and (char *)-1 (cancelled); an extended capability whose name repeats a standard name is ignored,
because tigetflag/tigetnum/tigetstr() always resolve a standard name to the standard slot; extended (user-defined) capabilities are the last ext_* slots, named by ext_Names.
Cross-check: setupterm() with use_env(FALSE) plus tigetflag/tigetnum/tigetstr on the same names; the field
'setupterm' records 'same', 'differs' or 'refused (err=N)'. Usage: ref.py cases.json out.json"""
import ctypes, json, os, subprocess, sys, tempfile, shutil
from ctypes import CDLL, POINTER, Structure, byref, c_byte, c_char_p, c_int, c_ushort, c_void_p
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import write_tree
CAPS = json.load(open(os.path.join(HERE, "caps.json")))
class TERMTYPE2(Structure):  # ncurses 6.5 term.h, NCURSES_XNAMES
    _fields_ = [("term_names", c_char_p), ("str_table", c_void_p), ("Booleans", POINTER(c_byte)), ("Numbers", POINTER(c_int)),
                ("Strings", POINTER(c_void_p)), ("ext_str_table", c_void_p), ("ext_Names", POINTER(c_char_p)),
                ("num_Booleans", c_ushort), ("num_Numbers", c_ushort), ("num_Strings", c_ushort),
                ("ext_Booleans", c_ushort), ("ext_Numbers", c_ushort), ("ext_Strings", c_ushort), ("spare", c_byte * 256)]
NEG1 = c_void_p(-1).value
def read_file(lib, path):
    t = TERMTYPE2()
    if lib._nc_read_file_entry(path.encode(), byref(t)) != 1: return dict(status="reject (_nc_read_file_entry)")
    nb, nn, ns = len(CAPS["bool"]), len(CAPS["num"]), len(CAPS["str"])
    en = [t.ext_Names[i].decode("latin-1") for i in range(t.ext_Booleans + t.ext_Numbers + t.ext_Strings)]
    bnames = [n for n, _ in CAPS["bool"]] + en[:t.ext_Booleans]
    nnames = [n for n, _ in CAPS["num"]] + en[t.ext_Booleans:t.ext_Booleans + t.ext_Numbers]
    snames = [n for n, _ in CAPS["str"]] + en[t.ext_Booleans + t.ext_Numbers:]
    assert (t.num_Booleans, t.num_Numbers, t.num_Strings) == (len(bnames), len(nnames), len(snames)), "layout"
    STD = {n for k in CAPS for n, _ in CAPS[k]}
    skip = lambda i, base, names: i >= base and names[i] in STD
    bools = sorted(set(bnames[i] for i in range(t.num_Booleans) if t.Booleans[i] == 1 and not skip(i, nb, bnames)))
    nums = {}
    for i in range(t.num_Numbers):
        if t.Numbers[i] >= 0 and not skip(i, nn, nnames): nums.setdefault(nnames[i], t.Numbers[i])
    strs = {}
    for i in range(t.num_Strings):
        p = t.Strings[i]
        if p and p != NEG1 and not skip(i, ns, snames): strs.setdefault(snames[i], ctypes.string_at(p).hex())
    return dict(status="ok", names=t.term_names.decode("latin-1").split("|"), bools=bools, nums=nums, strs=strs, ext=en)
def via_setupterm(lib, tree, tid, r):
    os.environ.update(TERMINFO=tree, HOME="/nonexistent"); os.environ.pop("TERMINFO_DIRS", None)
    lib.tigetstr.restype = c_void_p; lib.use_env(0)
    err = c_int(0); fd = os.open("/dev/null", os.O_WRONLY)
    if lib.setupterm(tid.encode(), fd, byref(err)) != 0: return f"refused (err={err.value})"
    ext = set(r.get("ext", []))
    names = ctypes.c_char_p.from_address(c_void_p.in_dll(lib, "cur_term").value).value.decode("latin-1").split("|")
    bools = sorted(n for n in [n for n, _ in CAPS["bool"]] + sorted(ext) if lib.tigetflag(n.encode()) == 1)
    nums = {}
    for n in [n for n, _ in CAPS["num"]] + sorted(ext):
        v = lib.tigetnum(n.encode())
        if v >= 0: nums[n] = v
    strs = {}
    for n in [n for n, _ in CAPS["str"]] + sorted(ext):
        v = lib.tigetstr(n.encode())
        if v and v != NEG1: strs[n] = ctypes.string_at(v).hex()
    same = (names, bools, nums, strs) == (r["names"], r["bools"], r["nums"], r["strs"])
    return "same" if same else "differs"
def one(tree, tid, path):
    lib = CDLL("libtinfo.so.6")
    r = read_file(lib, path)
    r["setupterm"] = via_setupterm(lib, tree, tid, r) if r["status"] == "ok" else "n/a"
    return r
def main():
    if sys.argv[1] == "--one": print(json.dumps(one(*sys.argv[2:5]))); return
    cases = json.load(open(sys.argv[1])); d = tempfile.mkdtemp(prefix="tiref-"); files = write_tree(d, cases)
    def run(c):
        try: p = subprocess.run([sys.executable, __file__, "--one", d, c["id"], files[c["id"]]], capture_output=True, text=True, timeout=30)
        except subprocess.TimeoutExpired: return dict(status="HANG")
        try: return json.loads(p.stdout.strip().split("\n")[-1])
        except Exception: return dict(status=f"CRASH rc={p.returncode}")
    with ThreadPoolExecutor(8) as ex: outs = list(ex.map(run, cases))
    shutil.rmtree(d)
    json.dump({c["id"]: o for c, o in zip(cases, outs)}, open(sys.argv[2], "w"), indent=0, sort_keys=True)
if __name__ == "__main__": main()
