#!/usr/bin/env python3
"""Python adapter. Usage: one.py file. Documented entry point: identify.identify.parse_shebang_from_file(path).
Prints {status, cmd}: cmd is the returned tuple as a list ([] when no shebang is reported)."""
import json, sys
try:
    from identify.identify import parse_shebang_from_file
    r = dict(status="ok", cmd=list(parse_shebang_from_file(sys.argv[1])))
except Exception as e: r = dict(status=f"ERR: {type(e).__name__}: {str(e)[:200]}", cmd=[])
print(json.dumps(r, ensure_ascii=False))
