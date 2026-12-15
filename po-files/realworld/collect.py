#!/usr/bin/env python3
"""One-time sample selection (already run; its output is sources.tsv). Downloads the trixie main Sources index from
deb.debian.org, keeps source packages whose Build-Depends name gettext, intltool or po-debconf, orders them by
sha1(name), and for each lists po/ and debian/po/ through the sources.debian.org API at the indexed version. It takes
one .po file per package (AppleDouble "._" files excluded; the path whose sha1(package/path) sorts lowest) until 400 files, and records the version,
path, sha256 and size of the file as served. Files are read into memory only and are not written to disk: PO headers
and comments carry translator names and addresses, so only the list and hashes are published."""
import hashlib, json, lzma, os, re, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); N = 400
IDX = "https://deb.debian.org/debian/dists/trixie/main/source/Sources.xz"
def get(u, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pubroot-pilots research"}), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404: return None
            time.sleep(3 * (i + 1))
        except Exception: time.sleep(3 * (i + 1))
    return None
def pre(p): return p[:4] if p.startswith("lib") else p[0]
def pick(p, v):
    v = v.split(":", 1)[-1]; files = []
    for d in ("po", "debian/po"):
        j = get(f"https://sources.debian.org/api/src/{p}/{v}/{d}/")
        if not j: continue
        try: c = json.loads(j).get("content", [])
        except Exception: continue
        files += [f"{d}/{x['name']}" for x in c if x.get("type") == "file" and x["name"].endswith(".po") and not x["name"].startswith("._")]  # ._x.po: macOS AppleDouble metadata, not PO
    if not files: return None
    path = min(files, key=lambda f: hashlib.sha1(f"{p}/{f}".encode()).hexdigest())
    b = get(f"https://sources.debian.org/data/main/{pre(p)}/{p}/{v}/{path}")
    return None if b is None else (path, hashlib.sha256(b).hexdigest(), len(b))
def main():
    raw = get(IDX); idxsha = hashlib.sha256(raw).hexdigest(); pk = {}
    for st in lzma.decompress(raw).decode("utf-8", "replace").split("\n\n"):
        d = {}; k = None
        for l in st.split("\n"):
            if l.startswith((" ", "\t")) and k: d[k] += " " + l.strip()
            elif ": " in l or l.endswith(":"): k, _, v = l.partition(":"); d[k] = v.strip()
        if "Package" in d and re.search(r"\b(gettext|intltool|po-debconf)\b", d.get("Build-Depends", "") + " " + d.get("Build-Depends-Indep", "")):
            pk[d["Package"]] = d["Version"]
    names = sorted(pk, key=lambda n: hashlib.sha1(n.encode()).hexdigest())
    rows = []; i = 0
    with ThreadPoolExecutor(4) as ex:
        while len(rows) < N and i < len(names):
            batch = names[i:i + 40]; i += 40
            for n, r in zip(batch, ex.map(lambda n: pick(n, pk[n]), batch)):
                if r and len(rows) < N: rows.append((n, pk[n]) + r)
            print(f"{len(rows)} files after {i} packages", file=sys.stderr)
    with open(os.path.join(HERE, "sources.tsv"), "w") as f:
        f.write(f"# trixie main Sources.xz sha256 {idxsha} ({len(pk)} source packages naming gettext, intltool or po-debconf), fetched {time.strftime('%Y-%m-%d')}\n")
        f.write("# package\tversion\tpath\tsha256\tbytes\n")
        for r in rows: f.write("\t".join(map(str, r)) + "\n")
    print(f"{len(rows)} files, {i} packages tried", file=sys.stderr)
if __name__ == "__main__": main()
