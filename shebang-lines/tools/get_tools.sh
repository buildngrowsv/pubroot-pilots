#!/bin/sh
# Download GNU coreutils 9.7-3 (for /usr/bin/env) and glibc 2.41-12+deb13u5 from the Debian 13 (trixie) main archive,
# check their SHA-256 against the values in the trixie Packages index, and unpack them into tools/root-src/ without
# installing anything. ref.py copies env and the loader and libc from there into each throwaway root.
set -eu
cd "$(dirname "$0")"
mkdir -p dl root-src
get() { # url sha256
  f=dl/$(basename "$1")
  [ -f "$f" ] || curl -fsS --retry 5 --retry-all-errors -o "$f" "$1"
  echo "$2  $f" | sha256sum -c --quiet - || { echo "sha256 mismatch: $f" >&2; rm -f "$f"; exit 1; }
  dpkg-deb -x "$f" root-src
}
get https://deb.debian.org/debian/pool/main/c/coreutils/coreutils_9.7-3_amd64.deb 1299ab6f9389a288eb2f5f3dd222c26cc777b9a2d5ecb6ee4cbd340cebcdada2
get https://deb.debian.org/debian/pool/main/g/glibc/libc6_2.41-12+deb13u5_amd64.deb b59b0625cd1a791375d40dab23a4d5d3d0641e3d0a773501becdc3725b7f99cf
ls root-src/usr/bin/env root-src/usr/lib/x86_64-linux-gnu/libc.so.6 root-src/usr/lib64/ld-linux-x86-64.so.2 >/dev/null
