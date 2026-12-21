#!/bin/sh
# Real-world sample: 21 binary RPMs from Rocky Linux 9 BaseOS (x86_64), listed in realworld/pins.txt.
# Each RPM is downloaded from https://dl.rockylinux.org/pub/rocky/9/BaseOS/x86_64/os/Packages/<pin>,
# and its cpio payload is extracted with rpm2cpio (rpm 4.20.1, Debian package) into results/.rw/cases/Wnnn.cpio.
# realworld/sources.tsv lists the RPM, its sha256, and the sha256 and size of the extracted cpio payload.
# run_all.sh deletes results/.rw. Needs: curl, rpm2cpio (RPM2CPIO), zstd (unzstd) if payloads are zstd-compressed.
set -eu
cd "$(dirname "$0")/.."
RPM2CPIO=${RPM2CPIO:-rpm2cpio}
BASE=https://dl.rockylinux.org/pub/rocky/9/BaseOS/x86_64/os/Packages
rm -rf results/.rw; mkdir -p results/.rw/rpm results/.rw/cases
printf 'id\trpm\trpm_sha256\tcpio_sha256\tcpio_size\n' > results/.rw/sources.tsv
i=0
while read -r p; do
  [ -n "$p" ] || continue
  i=$((i+1)); id=$(printf 'W%03d' $i)
  f=results/.rw/rpm/$(basename "$p")
  curl -sfL -o "$f" "$BASE/$p"
  "$RPM2CPIO" "$f" > results/.rw/cases/$id.cpio
  printf '%s\t%s\t%s\t%s\t%s\n' "$id" "$p" "$(sha256sum "$f" | cut -d' ' -f1)" "$(sha256sum results/.rw/cases/$id.cpio | cut -d' ' -f1)" "$(stat -c %s results/.rw/cases/$id.cpio)" >> results/.rw/sources.tsv
done < realworld/pins.txt
python3 - <<'PY'
import json
rows = [l.rstrip("\n").split("\t") for l in open("results/.rw/sources.tsv")][1:]
json.dump([dict(id=r[0], group="realworld", desc="cpio payload of Rocky Linux 9 RPM " + r[1]) for r in rows], open("results/.rw/realworld.cases.json", "w"), indent=1)
PY
