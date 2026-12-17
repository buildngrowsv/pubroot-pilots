#!/usr/bin/env python3
"""Write caps.json: the standard capability names (short, long) in ncurses order, read from libtinfo.so.6."""
import ctypes, json, os
lib = ctypes.CDLL("libtinfo.so.6")
def arr(sym):
    a = (ctypes.c_char_p * 1000).in_dll(lib, sym); out = []
    for x in a:
        if x is None: break
        out.append(x.decode())
    return out
caps = {k: [list(p) for p in zip(arr(k + "names"), arr(k + "fnames"))] for k in ("bool", "num", "str")}
json.dump(caps, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "caps.json"), "w"), indent=0)
print({k: len(v) for k, v in caps.items()})
