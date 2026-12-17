#!/usr/bin/env python3
"""Python adapters. Usage: one.py <lib> job.json out.json; lib: dateutil | zoneinfo-c | zoneinfo-py.
dateutil.tz.tzstr gets the TZ string (default posix_offset=False, as documented); zoneinfo (C and pure-Python
implementations of CPython's module) gets a TZif file whose footer is the TZ string."""
import io, json, sys, os
from datetime import datetime, timezone, timedelta
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from common import tzif
lib, job, out = sys.argv[1:4]
def mk(tz):
    if lib == "dateutil":
        from dateutil import tz as dtz
        return dtz.tzstr(tz)
    if lib == "zoneinfo-c":
        import zoneinfo
        from zoneinfo import _zoneinfo
        assert zoneinfo.ZoneInfo is not _zoneinfo.ZoneInfo, "C implementation not available"
        return zoneinfo.ZoneInfo.from_file(io.BytesIO(tzif(tz)), key="case")
    if lib == "zoneinfo-py":
        from zoneinfo import _zoneinfo
        return _zoneinfo.ZoneInfo.from_file(io.BytesIO(tzif(tz)), key="case")
E = datetime(1970, 1, 1, tzinfo=timezone.utc)
res = {}
for c in json.load(open(job)):
    try:
        z = mk(c["tz"]); r = []
        for s in c["inst"]:
            d = (E + timedelta(seconds=s)).astimezone(z)
            off = d.utcoffset(); dst = d.dst()
            r.append([int(off.total_seconds()), int(bool(dst)), d.tzname() or ""])
        res[c["id"]] = dict(status="ok", res=r)
    except Exception as e:
        res[c["id"]] = dict(status=f"reject: {type(e).__name__}: {str(e)[:100]}")
json.dump(res, open(out, "w"), separators=(",", ":"))
