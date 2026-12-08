#!/usr/bin/env python3
"""One-time sample selection (already run; its output is sources.tsv). Downloads the trixie main Sources index from
deb.debian.org, takes the 500 source packages whose sha1(name) sorts lowest, and records, for each, the version and
the sha256 and size of debian/changelog as served by sources.debian.org at that version. Changelogs are read into
memory only and are not written to disk: they contain maintainer names and addresses, so only the list and hashes
are published."""
import hashlib, lzma, os, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__))
IDX = "https://deb.debian.org/debian/dists/trixie/main/source/Sources.xz"
def get(u, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pubroot-pilots research"}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(2 * (i + 1))
        except Exception: time.sleep(2 * (i + 1))
    return None
def url(p, v):
    pre = p[:4] if p.startswith("lib") else p[0]
    return f"https://sources.debian.org/data/main/{pre}/{p}/{v}/debian/changelog"
def main():
    raw = get(IDX); idxsha = hashlib.sha256(raw).hexdigest()
    pk = {}
    for st in lzma.decompress(raw).decode("utf-8", "replace").split("\n\n"):
        d = dict(l.split(": ", 1) for l in st.split("\n") if ": " in l and not l.startswith(" "))
        if "Package" in d: pk[d["Package"]] = d["Version"]
    names = sorted(pk, key=lambda n: hashlib.sha1(n.encode()).hexdigest())
    rows = []; i = 0
    with ThreadPoolExecutor(4) as ex:
        while len(rows) < 500 and i < len(names):
            batch = names[i:i + 40]; i += 40
            for n, b in zip(batch, ex.map(lambda n: get(url(n, pk[n].split(":", 1)[-1])), batch)):
                if b is not None and len(rows) < 500: rows.append((n, pk[n], hashlib.sha256(b).hexdigest(), len(b)))
    with open(os.path.join(HERE, "sources.tsv"), "w") as f:
        f.write(f"# trixie main Sources.xz sha256 {idxsha} ({len(pk)} source packages), fetched {time.strftime('%Y-%m-%d')}\n")
        f.write("# package\tversion\tchangelog_sha256\tbytes\n")
        for r in rows: f.write("\t".join(map(str, r)) + "\n")
    print(f"{len(rows)} packages, {i} names tried", file=sys.stderr)
if __name__ == "__main__": main()
