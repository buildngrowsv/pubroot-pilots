#!/usr/bin/env bash
# Download GNU gettext 0.23.1 (Debian trixie: gettext, libgettextpo0) from deb.debian.org, check SHA-256, extract to tools/gettext.
set -euo pipefail
cd "$(dirname "$0")"
[ -x gettext/usr/bin/msgfmt ] && [ -f gettext/usr/lib/x86_64-linux-gnu/libgettextpo.so.0 ] && exit 0
mkdir -p dl gettext
while read -r sum path; do
  f=dl/$(basename "$path"); [ -f "$f" ] || curl -fsSL --retry 4 --retry-all-errors "https://deb.debian.org/debian/$path" -o "$f"
  echo "$sum  $f" | sha256sum -c --quiet
  dpkg-deb -x "$f" gettext
done <<'LIST'
25293e75989db79a1d4a6b942674b0e7243da54a0985f8d9df1b345d255d262b pool/main/g/gettext/gettext_0.23.1-2_amd64.deb
7c6adb58f84934170f9b92233c230f480151591e951359c81b3c791d27b1013f pool/main/g/gettext/libgettextpo0_0.23.1-2_amd64.deb
LIST
