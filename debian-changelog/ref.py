#!/usr/bin/env python3
"""Reference: dpkg-parsechangelog 1.22.22 (`-l FILE --all --format rfc822`), one stanza per entry.
Usage: ref.py cases.json out.json [--no-warnings]. Output per case: {rc, entries: [{source, version, distribution,
urgency, maintainer, date, timestamp}], warnings}. --no-warnings (real-world sample) stores only the warning count,
because dpkg quotes changelog lines, which can contain names."""
import json, os, subprocess, sys, tempfile, shutil
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from common import write_case
DPKG = os.path.join(HERE, "tools", "dpkg")
KEYS = {"Source": "source", "Version": "version", "Distribution": "distribution", "Urgency": "urgency",
        "Maintainer": "maintainer", "Date": "date", "Timestamp": "timestamp"}
def stanzas(text):
    out = []
    for block in text.split("\n\n"):
        if not block.strip(): continue
        d = {}; key = None
        for line in block.split("\n"):
            if line.startswith((" ", "\t")): continue
            if ":" in line:
                k, v = line.split(":", 1); key = k
                if k in KEYS: d[KEYS[k]] = v.strip()
        if d: out.append(d)
    return out
def run(d, case, nowarn):
    p = write_case(d, case)
    env = dict(os.environ, PERL5LIB=os.path.join(DPKG, "usr/share/perl5"), LC_ALL="C.UTF-8", TZ="UTC")
    r = subprocess.run(["perl", os.path.join(DPKG, "usr/bin/dpkg-parsechangelog"), "-l", p, "--all", "--format", "rfc822"],
                       capture_output=True, env=env)
    # Changes fields are indented continuation lines, so a blank line can only separate stanzas when it is truly empty
    # and the next line starts a field; dpkg writes " ." for blank lines inside Changes.
    ent = stanzas(r.stdout.decode("utf-8", "backslashreplace"))
    w = [x.replace(p, "<file>") for x in r.stderr.decode("utf-8", "replace").splitlines() if x.strip()]
    return dict(rc=r.returncode, entries=ent, warnings=len(w) if nowarn else w)
def main():
    nowarn = "--no-warnings" in sys.argv; args = [a for a in sys.argv[1:] if a != "--no-warnings"]
    cases = json.load(open(args[0])); d = tempfile.mkdtemp(prefix="dcref-")
    with ThreadPoolExecutor(8) as ex: res = dict(zip([c["id"] for c in cases], ex.map(lambda c: run(d, c, nowarn), cases)))
    shutil.rmtree(d)
    json.dump(res, open(args[1], "w"), indent=0, sort_keys=True, ensure_ascii=False)
    print(f"ref: {len(cases)} cases", file=sys.stderr)
if __name__ == "__main__": main()
