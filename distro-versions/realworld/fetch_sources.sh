#!/usr/bin/env bash
# Fetch the public advisory and index files used by build_pairs.py and build_upgrades.py into DIR (default ./src).
# The files change daily; sources.sha256 records the copies fetched on 2026-12-01 10:10-10:16 EST. The pair files
# rw_cases.json and up_cases.json built from those copies are committed, so run_all.sh needs no network.
set -euo pipefail
D=${1:-src}; mkdir -p "$D"; cd "$D"
get() { curl -fsSL "$1" -o "$2"; }
get https://security-tracker.debian.org/tracker/data/json security-tracker.debian.org_tracker_data_json
get https://secdb.alpinelinux.org/v3.22/main.json secdb.alpinelinux.org_v3.22_main.json
get https://dl-cdn.alpinelinux.org/alpine/v3.22/main/x86_64/APKINDEX.tar.gz dl-cdn.alpinelinux.org_alpine_v3.22_main_x86_64_APKINDEX.tar.gz
get https://osv-vulnerabilities.storage.googleapis.com/AlmaLinux/all.zip osv-vulnerabilities.storage.googleapis.com_AlmaLinux_all.zip
for r in bookworm trixie; do get https://deb.debian.org/debian/dists/$r/main/source/Sources.xz deb.debian.org_debian_dists_${r}_main_source_Sources.xz; done
for r in 44 45; do
  b=https://dl.fedoraproject.org/pub/fedora/linux/releases/$r/Everything/source/tree
  h=$(curl -fsSL $b/repodata/repomd.xml | grep -A6 'type="primary"' | grep -o 'repodata/[^"]*primary.xml.zst')
  get $b/$h fedora$r-src-primary.xml.zst
done
for v in 3.21 3.22; do for rp in main community; do get https://dl-cdn.alpinelinux.org/alpine/v$v/$rp/x86_64/APKINDEX.tar.gz alpine-$v-$rp-APKINDEX.tar.gz; done; done
sha256sum -c ../sources.sha256 || echo "NOTE: hashes differ from the 2026-12-01 copies (expected for a later fetch)"
