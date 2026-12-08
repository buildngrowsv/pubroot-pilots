#!/usr/bin/env python3
"""One-time sample selection (already run; its output is sources.tsv). From Debian trixie main, architecture all:
Contents-all.gz gives the packages that install usr/share/applications/*.desktop; binary-all/Packages.xz gives each
package's version, .deb path, size and sha256. Packages whose .deb is larger than 3 MB are skipped; of the rest, the
300 whose sha1(name) sorts lowest are taken, with every .desktop file they install there. Each .deb is downloaded,
its sha256 checked, and the sha256 of each .desktop file recorded. Files are not kept."""
import gzip, hashlib, io, lzma, os, re, subprocess, sys, tempfile, time, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
M = "https://deb.debian.org/debian/"
def get(u):
    for i in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "pubroot-pilots research"}), timeout=120) as r: return r.read()
        except Exception: time.sleep(3 * (i + 1))
    raise SystemExit(f"fetch failed: {u}")
def main():
    con = get(M + "dists/trixie/main/Contents-all.gz"); pk = get(M + "dists/trixie/main/binary-all/Packages.xz")
    files = {}
    for line in gzip.decompress(con).decode("utf-8", "replace").splitlines():
        m = re.match(r"^(usr/share/applications/[^/\s]+\.desktop)\s+(\S+)$", line)
        if m:
            for sp in m.group(2).split(","): files.setdefault(sp.split("/")[-1], []).append(m.group(1))
    meta = {}
    for st in lzma.decompress(pk).decode("utf-8", "replace").split("\n\n"):
        d = dict(l.split(": ", 1) for l in st.split("\n") if ": " in l and not l.startswith(" "))
        if d.get("Package") in files: meta[d["Package"]] = d
    names = sorted((n for n in files if n in meta and int(meta[n]["Size"]) <= 3_000_000), key=lambda n: hashlib.sha1(n.encode()).hexdigest())[:300]
    rows = []
    with tempfile.TemporaryDirectory() as t:
        for n in names:
            d = meta[n]; b = get(M + d["Filename"])
            assert hashlib.sha256(b).hexdigest() == d["SHA256"], n
            deb = os.path.join(t, "p.deb"); open(deb, "wb").write(b)
            tar = subprocess.run(["dpkg-deb", "--fsys-tarfile", deb], capture_output=True, check=True).stdout
            import tarfile
            with tarfile.open(fileobj=io.BytesIO(tar)) as tf:
                for p in sorted(set(files[n])):
                    try: m = tf.getmember("./" + p)
                    except KeyError: continue
                    if not m.isfile(): continue   # symlinks are skipped
                    rows.append((n, d["Version"], d["Filename"], d["SHA256"], p, hashlib.sha256(tf.extractfile(m).read()).hexdigest()))
    with open(os.path.join(HERE, "sources.tsv"), "w") as f:
        f.write(f"# Debian trixie main, arch all; Contents-all.gz sha256 {hashlib.sha256(con).hexdigest()}, binary-all Packages.xz sha256 {hashlib.sha256(pk).hexdigest()}, fetched {time.strftime('%Y-%m-%d')}\n")
        f.write(f"# {len(files)} packages install a .desktop file; {sum(1 for n in files if n in meta and int(meta[n]['Size']) <= 3_000_000)} of them have a .deb of 3 MB or less; 300 taken\n")
        f.write("# package\tversion\tdeb_path\tdeb_sha256\tdesktop_path\tdesktop_sha256\n")
        for r in rows: f.write("\t".join(r) + "\n")
    print(f"{len(rows)} desktop files from {len(set(r[0] for r in rows))} packages", file=sys.stderr)
if __name__ == "__main__": main()
