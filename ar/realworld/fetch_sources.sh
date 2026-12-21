#!/bin/sh
# Real-world sample: 24 binary .deb packages from Debian 13 (trixie) main, listed in realworld/pins.txt.
# Each .deb is an ar archive. It is downloaded from https://deb.debian.org/debian/<pin> into results/.rw/cases/Wnnn.deb.
# realworld/sources.tsv lists the package path, and the SHA-256 and size of the .deb. run_all.sh deletes results/.rw.
set -eu
cd "$(dirname "$0")/.."
BASE=https://deb.debian.org/debian
rm -rf results/.rw; mkdir -p results/.rw/cases
printf 'id\tdeb\tdeb_sha256\tdeb_size\n' > results/.rw/sources.tsv
i=0
while read -r p; do
  [ -n "$p" ] || continue
  i=$((i+1)); id=$(printf 'W%03d' $i)
  f=results/.rw/cases/$id.deb
  curl -sfL -o "$f" "$BASE/$p"
  printf '%s\t%s\t%s\t%s\n' "$id" "$p" "$(sha256sum "$f" | cut -d' ' -f1)" "$(stat -c %s "$f")" >> results/.rw/sources.tsv
done < realworld/pins.txt
python3 - <<'PY'
import json
rows = [l.rstrip("\n").split("\t") for l in open("results/.rw/sources.tsv")][1:]
json.dump([dict(id=r[0], group="realworld", desc="Debian 13 .deb " + r[1]) for r in rows], open("results/.rw/realworld.cases.json", "w"), indent=1)
PY
