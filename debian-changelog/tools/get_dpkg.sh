#!/usr/bin/env bash
# Download dpkg-dev and libdpkg-perl 1.22.22 (Debian trixie) from deb.debian.org, check SHA-256, extract to tools/dpkg.
set -euo pipefail
cd "$(dirname "$0")"
[ -x dpkg/usr/bin/dpkg-parsechangelog ] && exit 0
mkdir -p dl dpkg
while read -r sum path; do
  f=dl/$(basename "$path"); [ -f "$f" ] || curl -fsSL "https://deb.debian.org/debian/$path" -o "$f"
  echo "$sum  $f" | sha256sum -c --quiet
  dpkg-deb -x "$f" dpkg
done <<'LIST'
6d4020421740a70e1fb9c41b07f8bb8306d93aef6fea1a8ce11a1f839921f414 pool/main/d/dpkg/dpkg-dev_1.22.22_all.deb
b41eaeb4879091023f8c1a058510844a244d3d0bd0f437e0e05d58213e36fd9f pool/main/d/dpkg/libdpkg-perl_1.22.22_all.deb
LIST
