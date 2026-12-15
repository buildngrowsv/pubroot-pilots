#!/usr/bin/env python3
"""One-time selection of the real-world sample (already run; its output is sources.tsv). From the Debian 13 (trixie)
main Sources index, packages in format "3.0 (quilt)" whose debian.tar.xz is at most 200 kB, taken in sha1(name) order;
for each, the debian.tar.xz is downloaded and checked against the index's SHA-256, and among the patches listed in
debian/patches/series (comments and options removed) the one whose sha1(package/path) sorts lowest is kept. Stops at
400 patches. Listed: package, version, tarball path, tarball sha256, patch path, patch sha256, size. Patches carry
author names and addresses in their headers, so no patch content is kept."""
import hashlib, io, lzma, os, sys, tarfile, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); M = "https://deb.debian.org/debian/"; N = 400
def get(u):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pubroot-pilots research"}), timeout=120) as r: return r.read()
        except Exception:
            if i == 3: raise
def main():
    src = lzma.decompress(get(M + "dists/trixie/main/source/Sources.xz")).decode("utf-8", "replace")
    pk = []
    for st in src.split("\n\n"):
        f = {}; cur = None
        for l in st.split("\n"):
            if l[:1] in (" ", "\t") and cur: f[cur] += "\n" + l.strip()
            elif ":" in l: cur, v = l.split(":", 1); f[cur] = v.strip()
        if f.get("Format") != "3.0 (quilt)": continue
        for l in f.get("Checksums-Sha256", "").split("\n"):
            p = l.split()
            if len(p) == 3 and p[2].endswith(".debian.tar.xz") and int(p[1]) <= 200_000:
                pk.append((hashlib.sha1(f["Package"].encode()).hexdigest(), f["Package"], f["Version"], f["Directory"] + "/" + p[2], p[0]))
    pk.sort(); rows = []; tried = 0
    for _, name, ver, path, sha in pk:
        if len(rows) >= N: break
        tried += 1
        try: b = get(M + path)
        except Exception: continue
        if hashlib.sha256(b).hexdigest() != sha: continue
        try: t = tarfile.open(fileobj=io.BytesIO(b), mode="r:xz")
        except Exception: continue
        names = {m.name: m for m in t.getmembers() if m.isfile()}
        if "debian/patches/series" not in names: continue
        ser = [l.split("#", 1)[0].split()[0] for l in t.extractfile(names["debian/patches/series"]).read().decode("utf-8", "replace").splitlines() if l.split("#", 1)[0].strip()]
        cand = sorted((hashlib.sha1(f"{name}/debian/patches/{s}".encode()).hexdigest(), "debian/patches/" + s) for s in ser if "debian/patches/" + s in names)
        if not cand: continue
        pth = cand[0][1]; data = t.extractfile(names[pth]).read()
        rows.append((name, ver, path, sha, pth, hashlib.sha256(data).hexdigest(), len(data)))
        if len(rows) % 50 == 0: print(len(rows), tried, file=sys.stderr)
    with open(os.path.join(HERE, "sources.tsv"), "w") as f:
        f.write(f"# Debian trixie main, 3.0 (quilt) packages with debian.tar.xz <= 200 kB in sha1(name) order: {len(pk)} eligible, {tried} tried, {len(rows)} patches\n")
        f.write("# package\tversion\ttarball\ttarball_sha256\tpatch\tpatch_sha256\tsize\n")
        for r in rows: f.write("\t".join(map(str, r)) + "\n")
    print(len(rows), "patches from", tried, "packages", file=sys.stderr)
if __name__ == "__main__": main()
