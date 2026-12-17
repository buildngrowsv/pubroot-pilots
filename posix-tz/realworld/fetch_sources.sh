#!/bin/sh
# Real-world TZ strings. (1) The footer of every TZif file in Debian trixie tzdata 2026f-0+deb13u1 (package SHA-256
# pinned in realworld/pins.txt). (2) zones.json of nayarsystems/posix_tz_db at a pinned commit (TZ strings used by
# embedded firmware, e.g. ESP32 and Arduino projects), SHA-256 pinned. Copies go to results/.rw and are deleted by run_all.sh.
set -eu
cd "$(dirname "$0")/.."
mkdir -p results/.rw/x
DEB=results/.rw/tzdata.deb
curl -sSf -o "$DEB" "https://deb.debian.org/debian/pool/main/t/tzdata/tzdata_2026f-0+deb13u1_all.deb"
echo "$(awk '$1=="tzdata"{print $2}' realworld/pins.txt)  $DEB" | sha256sum -c --quiet
dpkg-deb -x "$DEB" results/.rw/x
C=$(awk '$1=="posix_tz_db_commit"{print $2}' realworld/pins.txt)
curl -sSf -o results/.rw/zones.json "https://raw.githubusercontent.com/nayarsystems/posix_tz_db/$C/zones.json"
echo "$(awk '$1=="posix_tz_db_zones.json"{print $2}' realworld/pins.txt)  results/.rw/zones.json" | sha256sum -c --quiet
python3 realworld/list_sources.py > realworld/sources.tsv.new
if [ -f realworld/sources.tsv ] && ! cmp -s realworld/sources.tsv realworld/sources.tsv.new; then echo "sources.tsv changed" >&2; fi
mv realworld/sources.tsv.new realworld/sources.tsv
