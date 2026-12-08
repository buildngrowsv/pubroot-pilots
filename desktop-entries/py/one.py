#!/usr/bin/env python3
"""Python adapters. Usage: one.py {pyxdg|desktop-entry-lib} FILE -> {status, values} on stdout.
pyxdg 0.28: xdg.DesktopEntry.DesktopEntry(FILE); get(key) for strings, get(key, type="boolean"), get(key, list=True);
  localized Name through xdg.Locale.update(locale) then get("Name", locale=True).
desktop-entry-lib 5.0: DesktopEntry.from_file(FILE); attributes Type, Name/GenericName/Comment (.default_text),
  Icon, Exec, Terminal, NoDisplay, Hidden, Categories, MimeType; localized Name through
  Name.get_translated_text(), which reads the process locale from locale.getlocale(); the adapter replaces
  locale.getlocale with a function returning (locale, "UTF-8") so no system locale has to be generated."""
import json, sys, warnings, locale as pylocale
sys.path.insert(0, __file__.rsplit("/", 2)[0]); from common import STRINGS, BOOLS, LISTS, LOCALES
lib, path = sys.argv[1], sys.argv[2]
v = {}
try:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if lib == "pyxdg":
            import xdg.Locale
            from xdg.DesktopEntry import DesktopEntry
            e = DesktopEntry(path)
            for k in STRINGS: v[k] = e.get(k)
            for k in BOOLS: v[k] = e.get(k, type="boolean")
            for k in LISTS: v[k] = e.get(k, list=True)
            for loc in LOCALES:
                xdg.Locale.update(loc); v["Name@" + loc] = e.get("Name", locale=True)
        else:
            from desktop_entry_lib import DesktopEntry
            e = DesktopEntry.from_file(path)
            for k in STRINGS:
                a = getattr(e, k, None); v[k] = a.default_text if hasattr(a, "default_text") else a
            for k in BOOLS: v[k] = getattr(e, k)
            for k in LISTS: v[k] = getattr(e, k)
            for loc in LOCALES:
                pylocale.getlocale = lambda *a, _l=loc: (_l, "UTF-8")
                v["Name@" + loc] = e.Name.get_translated_text()
    print(json.dumps(dict(status="ok", values=v), ensure_ascii=False, default=str))
except Exception as ex:
    print(json.dumps(dict(status=f"ERR: {type(ex).__name__}: {ex}".replace(path, "<file>")[:200], values={}), ensure_ascii=False))
