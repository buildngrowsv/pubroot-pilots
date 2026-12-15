#!/usr/bin/env python3
"""Python adapters. Usage: one.py unidiff|whatthepatch file. Prints {status, files: [[old, new, added, deleted, binary]]}.
unidiff: PatchSet(open(file, encoding="utf-8", errors="surrogateescape")) -> source_file, target_file, added, removed,
is_binary_file. whatthepatch: parse_patch(text) -> header.old_path/new_path, changes (old None = added, new None =
deleted); binary when the library sets no changes and the text has a binary marker is not inferred (no model)."""
import json, sys
def esc(s): return None if s is None else s.encode("utf-8", "surrogateescape").decode("utf-8", "backslashreplace")
def main():
    lib, path = sys.argv[1:3]
    text = open(path, encoding="utf-8", errors="surrogateescape", newline="").read()
    try:
        files = []
        if lib == "unidiff":
            import unidiff, io
            for f in unidiff.PatchSet(io.StringIO(text)):
                files.append([esc(f.source_file), esc(f.target_file), f.added, f.removed, bool(f.is_binary_file)])
        else:
            import whatthepatch
            for d in whatthepatch.parse_patch(text):
                h = d.header; ch = d.changes or []
                a = sum(1 for c in ch if c.old is None and c.new is not None); r = sum(1 for c in ch if c.new is None and c.old is not None)
                files.append([esc(h.old_path) if h else None, esc(h.new_path) if h else None, a, r, False])
        r = dict(status="ok", files=files)
    except Exception as e:
        r = dict(status="error", message=f"{type(e).__name__}: {e}"[:200], files=[])
    print(json.dumps(r, ensure_ascii=False))
if __name__ == "__main__": main()
