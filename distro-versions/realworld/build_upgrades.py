#!/usr/bin/env python3
"""Build real-world upgrade pairs: the same source package in two consecutive releases. Usage: build_upgrades.py SRC_DIR
  deb: Debian bookworm -> trixie main Sources.xz (first stanza per source package)
  rpm: Fedora 44 -> 45 Everything source primary.xml.zst (EVR written as [E:]V-R, epoch only when non-zero)
  apk: Alpine v3.21 -> v3.22, main + community x86_64 APKINDEX, keyed by origin
Also: rpm version-part pairs (upv-*), the [E:] and -R stripped, for the comparators that take version strings only.
Only packages present in both releases with different version strings are kept; the pair is (old, new).
Writes up_cases.json and up_counts.json (with counts of version features). Fetched 2026-12-01 EST; sha256 in sources.sha256."""
import json, lzma, os, re, subprocess, sys, tarfile, collections
S = sys.argv[1]
def P(n): return os.path.join(S, n)
def deb(rel):
    v = {}
    for blk in lzma.open(P(f"deb.debian.org_debian_dists_{rel}_main_source_Sources.xz"), "rt").read().split("\n\n"):
        m = re.search(r"^Package: (\S+)", blk, re.M); n = re.search(r"^Version: (\S+)", blk, re.M)
        if m and n: v.setdefault(m.group(1), n.group(1))
    return v
def fed(rel):
    x = subprocess.run(["zstd", "-dc", P(f"fedora{rel}-src-primary.xml.zst")], capture_output=True, text=True).stdout
    v = {}
    for m in re.finditer(r'<name>([^<]+)</name>.*?<version epoch="(\d+)" ver="([^"]+)" rel="([^"]+)"/>', x, re.S):
        n, e, ver, r = m.groups(); v.setdefault(n, (f"{e}:" if e != "0" else "") + f"{ver}-{r}")
    return v
def alp(rel):
    v = {}
    for rp in ("main", "community"):
        with tarfile.open(P(f"alpine-{rel}-{rp}-APKINDEX.tar.gz")) as t: txt = t.extractfile("APKINDEX").read().decode()
        for blk in txt.split("\n\n"):
            f = dict(l.split(":", 1) for l in blk.splitlines() if len(l) > 2 and l[1] == ":")
            if "V" in f: v.setdefault(f.get("o", f.get("P")), f["V"])
    return v
out, counts = [], {}
for fam, (old, new) in (("deb", (deb("bookworm"), deb("trixie"))), ("rpm", (fed(44), fed(45))), ("apk", (alp("3.21"), alp("3.22")))):
    pairs = sorted((n, old[n], new[n]) for n in old if n in new and old[n] != new[n])
    for k, (n, a, b) in enumerate(pairs): out.append(dict(id=f"up-{fam}-{k:05d}", fam=fam, pkg=n, a=a, b=b))
    allv = set(old.values()) | set(new.values())
    feat = collections.Counter()
    for s in allv:
        for name, rx in (("tilde", r"~"), ("caret", r"\^"), ("epoch", r"^\d+:"), ("leading_zero_segment", r"(^|[^0-9])0\d"),
                         ("apk_vcs_suffix", r"_(cvs|svn|git|hg)\d*"), ("apk_pre_suffix", r"_(alpha|beta|pre|rc)\d*"), ("apk_p_suffix", r"_p\d*"),
                         ("long_number_19plus_digits", r"\d{19,}"), ("plus", r"\+")):
            if re.search(rx, s): feat[name] += 1
    counts[fam] = dict(old_packages=len(old), new_packages=len(new), pairs=len(pairs), distinct_versions=len(allv), features=dict(sorted(feat.items())))
# version-part pairs for the string-only rpm comparators: Fedora pairs whose version parts differ, compared as plain strings
vp = sorted({(re.sub(r"^\d+:", "", c["a"]).rsplit("-", 1)[0], re.sub(r"^\d+:", "", c["b"]).rsplit("-", 1)[0]) for c in out if c["fam"] == "rpm"})
vp = [(a, b) for a, b in vp if a != b]
for k, (a, b) in enumerate(vp): out.append(dict(id=f"upv-rpm-{k:05d}", fam="rpm", pkg="", a=a, b=b))
counts["rpm"]["version_part_pairs"] = len(vp); counts["rpm"]["version_part_pairs_with_caret"] = sum("^" in a + b for a, b in vp)
json.dump(out, open("up_cases.json", "w")); json.dump(counts, open("up_counts.json", "w"), indent=1); print(json.dumps(counts))
