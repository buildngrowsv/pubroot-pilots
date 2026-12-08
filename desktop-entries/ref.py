#!/usr/bin/env python3
"""Reference: GLib 2.84.4 GKeyFile (Debian trixie libglib2.0-0t64 2.84.4-3~deb13u5, loaded with ctypes from tools/glib).
Usage: ref.py cases.json out.json. Files are loaded with G_KEY_FILE_KEEP_TRANSLATIONS, so the localized lookups
do not depend on the locale of the process running ref.py. Per case:
  load: "ok", or "reject" when g_key_file_load_from_data fails or the first group is not [Desktop Entry]
        (the check g_desktop_app_info_load_from_keyfile makes before reading any key);
  values (group "Desktop Entry"): get_string for Type, Name, GenericName, Comment, Icon, Exec; get_boolean for
  Terminal, NoDisplay, Hidden; get_string_list for Categories, MimeType; get_locale_string("Name", locale) for
  de_DE and sr_RS@latin. A key that is missing, or whose value GLib refuses (an invalid escape, a non-boolean),
  is null; the error code is kept in "errors"."""
import ctypes as C, json, os, sys
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import STRINGS, BOOLS, LISTS, LOCALES, write_case
g = C.CDLL(os.path.join(HERE, "tools/glib/usr/lib/x86_64-linux-gnu/libglib-2.0.so.0"))
class GError(C.Structure): _fields_ = [("domain", C.c_uint32), ("code", C.c_int), ("message", C.c_char_p)]
EP = C.POINTER(C.POINTER(GError))
g.g_key_file_new.restype = C.c_void_p
g.g_key_file_free.argtypes = [C.c_void_p]
g.g_key_file_load_from_data.argtypes = [C.c_void_p, C.c_char_p, C.c_size_t, C.c_int, EP]
g.g_key_file_get_start_group.argtypes = [C.c_void_p]; g.g_key_file_get_start_group.restype = C.c_void_p
for fn in ("g_key_file_get_string",): getattr(g, fn).argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, EP]; getattr(g, fn).restype = C.c_void_p
g.g_key_file_get_locale_string.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, C.c_char_p, EP]; g.g_key_file_get_locale_string.restype = C.c_void_p
g.g_key_file_get_boolean.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, EP]; g.g_key_file_get_boolean.restype = C.c_int
g.g_key_file_get_string_list.argtypes = [C.c_void_p, C.c_char_p, C.c_char_p, C.POINTER(C.c_size_t), EP]
g.g_key_file_get_string_list.restype = C.POINTER(C.c_char_p)
g.g_free.argtypes = [C.c_void_p]; g.g_strfreev.argtypes = [C.c_void_p]; g.g_error_free.argtypes = [C.c_void_p]
GRP = b"Desktop Entry"
def dec(b): return b.decode("utf-8", "backslashreplace")
def err(e):
    if not e: return None
    c = e.contents.code; g.g_error_free(e); return c
def take(p):
    if not p: return None
    s = dec(C.string_at(p)); g.g_free(p); return s
def run(case):
    data = case["text"].encode("latin-1" if case.get("latin1") else "utf-8") if "path" not in case else open(case["path"], "rb").read()
    kf = g.g_key_file_new(); e = C.POINTER(GError)()
    ok = g.g_key_file_load_from_data(kf, data, len(data), 2, C.byref(e))  # 2 = G_KEY_FILE_KEEP_TRANSLATIONS
    out = dict(load="ok", values={}, errors={})
    if not ok:
        out.update(load="reject", load_error=err(e)); g.g_key_file_free(kf); return out
    sg = take(g.g_key_file_get_start_group(kf))
    if sg != "Desktop Entry":
        out.update(load="reject", load_error="first group is not [Desktop Entry]"); g.g_key_file_free(kf); return out
    v, er = out["values"], out["errors"]
    for k in STRINGS:
        e = C.POINTER(GError)(); v[k] = take(g.g_key_file_get_string(kf, GRP, k.encode(), C.byref(e))); c = err(e)
        if c not in (None, 3): er[k] = c  # 3 = G_KEY_FILE_ERROR_KEY_NOT_FOUND
    for k in BOOLS:
        e = C.POINTER(GError)(); b = g.g_key_file_get_boolean(kf, GRP, k.encode(), C.byref(e)); c = err(e)
        v[k] = None if c is not None else bool(b)
        if c not in (None, 3): er[k] = c  # 3 = G_KEY_FILE_ERROR_KEY_NOT_FOUND
    for k in LISTS:
        e = C.POINTER(GError)(); n = C.c_size_t(0); a = g.g_key_file_get_string_list(kf, GRP, k.encode(), C.byref(n), C.byref(e)); c = err(e)
        v[k] = None if not a else [dec(a[i]) for i in range(n.value)]
        if a: g.g_strfreev(a)
        if c not in (None, 3): er[k] = c  # 3 = G_KEY_FILE_ERROR_KEY_NOT_FOUND
    for loc in LOCALES:
        e = C.POINTER(GError)(); v["Name@" + loc] = take(g.g_key_file_get_locale_string(kf, GRP, b"Name", loc.encode(), C.byref(e))); c = err(e)
        if c not in (None, 3): er["Name@" + loc] = c
    g.g_key_file_free(kf)
    return out
def main():
    cases = json.load(open(sys.argv[1]))
    res = {c["id"]: run(c) for c in cases}
    json.dump(res, open(sys.argv[2], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"ref: {len(cases)} cases", file=sys.stderr)
if __name__ == "__main__": main()
