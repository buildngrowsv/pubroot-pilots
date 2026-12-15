#!/usr/bin/env python3
"""Python adapters. Usage: one.py polib|babel file.po. Documented entry points with default options:
polib.pofile(path); babel.messages.pofile.read_po(binary file). Prints {status, entries}."""
import json, sys, warnings
warnings.simplefilter("ignore")
def ent(ctx, mid, plural, strs, fuzzy, obsolete):
    return dict(ctx=ctx, id=mid, plural=plural, str=list(strs), fuzzy=bool(fuzzy), obsolete=bool(obsolete))
def run_polib(path):
    import polib
    po = polib.pofile(path)
    out = []
    for e in po:
        strs = [e.msgstr_plural[k] for k in sorted(e.msgstr_plural)] if e.msgid_plural else [e.msgstr]
        out.append(ent(e.msgctxt, e.msgid, e.msgid_plural or None, strs, "fuzzy" in e.flags, e.obsolete))
    return out
def run_babel(path):
    from babel.messages.pofile import read_po
    with open(path, "rb") as f: cat = read_po(f)
    out = []
    def conv(m, obsolete):
        if isinstance(m.id, (tuple, list)):
            s = m.string if isinstance(m.string, (tuple, list)) else (m.string,)
            return ent(m.context, m.id[0], m.id[1], s, m.fuzzy, obsolete)
        s = m.string[0] if isinstance(m.string, (tuple, list)) else m.string
        return ent(m.context, m.id, None, [s], m.fuzzy, obsolete)
    for m in cat: out.append(conv(m, False))
    for m in cat.obsolete.values(): out.append(conv(m, True))
    return out
if __name__ == "__main__":
    lib, path = sys.argv[1], sys.argv[2]
    try: r = dict(status="ok", entries=(run_polib if lib == "polib" else run_babel)(path))
    except Exception as e: r = dict(status=f"ERR: {type(e).__name__}: {str(e)[:200]}", entries=[])
    print(json.dumps(r, ensure_ascii=False))
