#!/usr/bin/env python3
"""One-time sample selection (already run; its output is sources.tsv). From the Debian 13 (trixie) main archive,
reads Contents-all.gz (files of architecture-independent packages) and Packages.xz for binary-all, keeps packages
that install something under usr/bin/ or usr/sbin/ and whose .deb is at most 300 kB, orders them by sha1(name),
downloads each .deb, and takes the usr/bin or usr/sbin file whose sha1(package/path) sorts lowest among those that
start with "#!", until 400 files. Records package, version, .deb path and sha256, file path and file sha256.
Nothing is kept on disk."""
import gzip, hashlib, io, lzma, os, subprocess, sys, tarfile, tempfile, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); N = 400; M = "https://deb.debian.org/debian/"
def get(u, tries=5):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pubroot-pilots research"}), timeout=120) as r: return r.read()
        except Exception: time.sleep(3 * (i + 1))
    return None
def main():
    cont = gzip.decompress(get(M + "dists/trixie/main/Contents-all.gz")).decode("utf-8", "replace")
    bins = {}
    for l in cont.splitlines():
        path, _, locs = l.rpartition(" ")
        path = path.strip()
        if path.startswith(("usr/bin/", "usr/sbin/")):
            for loc in locs.split(","): bins.setdefault(loc.rsplit("/", 1)[-1], []).append(path)
    raw = get(M + "dists/trixie/main/binary-all/Packages.xz"); idxsha = hashlib.sha256(raw).hexdigest(); pk = {}
    for st in lzma.decompress(raw).decode().split("\n\n"):
        d = dict(l.split(": ", 1) for l in st.split("\n") if ": " in l and not l.startswith(" "))
        if d.get("Package") in bins and int(d.get("Size", "0")) <= 300_000: pk[d["Package"]] = d
    names = sorted(pk, key=lambda n: hashlib.sha1(n.encode()).hexdigest()); rows = []; tried = 0
    for n in names:
        if len(rows) >= N: break
        tried += 1; d = pk[n]; deb = get(M + d["Filename"])
        if deb is None or hashlib.sha256(deb).hexdigest() != d["SHA256"]: continue
        with tempfile.NamedTemporaryFile(suffix=".deb") as f:
            f.write(deb); f.flush()
            tar = subprocess.run(["dpkg-deb", "--fsys-tarfile", f.name], capture_output=True).stdout
        heads = {}
        with tarfile.open(fileobj=io.BytesIO(tar)) as t:
            for m in t.getmembers():
                p = m.name.lstrip("./")
                if m.isfile() and p.startswith(("usr/bin/", "usr/sbin/")):
                    b = t.extractfile(m).read()
                    if b.startswith(b"#!"): heads[p] = hashlib.sha256(b).hexdigest()
        if heads:
            p = min(heads, key=lambda p: hashlib.sha1(f"{n}/{p}".encode()).hexdigest())
            rows.append((n, d["Version"], d["Filename"], d["SHA256"], p, heads[p]))
        if tried % 50 == 0: print(f"{len(rows)} files after {tried} packages", file=sys.stderr)
    with open(os.path.join(HERE, "sources.tsv"), "w") as f:
        f.write(f"# trixie main binary-all Packages.xz sha256 {idxsha} ({len(pk)} packages of at most 300 kB installing usr/bin or usr/sbin files), fetched {time.strftime('%Y-%m-%d')}\n")
        f.write("# package\tversion\tdeb_path\tdeb_sha256\tfile\tfile_sha256\n")
        for r in rows: f.write("\t".join(r) + "\n")
    print(f"{len(rows)} files, {tried} packages tried", file=sys.stderr)
if __name__ == "__main__": main()
