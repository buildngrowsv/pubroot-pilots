#!/bin/sh
# Fetch the .po files listed in sources.tsv from sources.debian.org into results/.rw/ (git-ignored) and check each
# sha256. A file whose hash differs is reported and left out; the script exits non-zero unless every file is present.
# run_all.sh deletes results/.rw/ after the run, because PO files carry translator names and addresses.
set -eu
cd "$(dirname "$0")/.."
mkdir -p results/.rw
grep -v '^#' realworld/sources.tsv | while IFS="$(printf '\t')" read -r pkg ver path sha bytes; do
  v=${ver#*:}; case $pkg in lib*) pre=$(printf %.4s "$pkg");; *) pre=$(printf %.1s "$pkg");; esac
  out="results/.rw/$pkg.po"
  if [ -f "$out" ] && [ "$(sha256sum "$out" | cut -d' ' -f1)" = "$sha" ]; then continue; fi
  curl -fsS --retry 6 --retry-all-errors --retry-delay 3 -A "pubroot-pilots research" -o "$out" "https://sources.debian.org/data/main/$pre/$pkg/$v/$path" || { echo "fetch failed: $pkg $ver" >&2; rm -f "$out"; continue; }
  [ "$(sha256sum "$out" | cut -d' ' -f1)" = "$sha" ] || { echo "hash mismatch: $pkg $ver" >&2; rm -f "$out"; }
done
n=$(ls results/.rw | wc -l); want=$(grep -vc '^#' realworld/sources.tsv)
echo "fetched $n of $want" >&2
[ "$n" -eq "$want" ] || { echo "incomplete sample: rerun to fetch the rest (files already fetched are kept)" >&2; exit 1; }
