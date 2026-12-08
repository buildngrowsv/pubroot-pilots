#!/bin/sh
# Download libglib2.0-0t64 2.84.4-3~deb13u5 (Debian trixie, amd64) and unpack it into tools/glib/ with dpkg-deb -x.
# The sha256 is the one in trixie main binary-amd64 Packages. ref.py loads tools/glib/usr/lib/x86_64-linux-gnu/libglib-2.0.so.0.
set -eu
cd "$(dirname "$0")"
mkdir -p dl
f=dl/libglib2.0-0t64_2.84.4-3~deb13u5_amd64.deb
[ -f "$f" ] || curl -fsS --retry 5 -o "$f" "https://deb.debian.org/debian/pool/main/g/glib2.0/libglib2.0-0t64_2.84.4-3~deb13u5_amd64.deb"
echo "e2baf92c57d1db1753e5781a61450d9a01e7833c7bd2dfe87776a6811c11ecc2  $f" | sha256sum -c - >/dev/null
rm -rf glib && dpkg-deb -x "$f" glib
