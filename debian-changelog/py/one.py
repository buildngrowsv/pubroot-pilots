#!/usr/bin/env python3
"""python-debian 1.1.1 adapter. Usage: one.py FILE -> {status, entries} on stdout.
debian.changelog.Changelog(file bytes) with its defaults (strict=False), one record per block: package, version,
distributions, urgency, author, date."""
import json, sys, warnings
from debian.changelog import Changelog
data = open(sys.argv[1], "rb").read()
try:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = Changelog(data)
    ent = []
    for b in c:
        ent.append(dict(source=b.package, version=None if b.version is None else str(b.version),
                        distribution=b.distributions, urgency=b.urgency, maintainer=b.author, date=b.date))
    print(json.dumps(dict(status="ok", entries=ent), ensure_ascii=False))
except Exception as e:
    print(json.dumps(dict(status=f"ERR: {type(e).__name__}: {e}"[:200], entries=[]), ensure_ascii=False))
