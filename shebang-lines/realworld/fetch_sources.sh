#!/bin/sh
# Download the .debs listed in sources.tsv from deb.debian.org into results/.rw/debs/, check each sha256, extract the
# listed script into results/.rw/files/ (mode 755) and check its sha256. Exits non-zero if anything is missing or
# differs. Both directories are git-ignored and deleted by run_all.sh: the files are redistributed by Debian under
# their packages' licences, so only the list and hashes are kept in this repository.
set -eu
cd "$(dirname "$0")/.."
mkdir -p results/.rw/debs results/.rw/files
bad=0
grep -v '^#' realworld/sources.tsv | {
while IFS="$(printf '\t')" read -r pkg ver debp debsha path sha; do
  deb="results/.rw/debs/$(basename "$debp")"
  if [ ! -f "$deb" ] || [ "$(sha256sum "$deb" | cut -d' ' -f1)" != "$debsha" ]; then
    curl -fsS --retry 6 --retry-all-errors --retry-delay 3 -o "$deb" "https://deb.debian.org/debian/$debp" || { echo "fetch failed: $debp" >&2; bad=1; continue; }
  fi
  [ "$(sha256sum "$deb" | cut -d' ' -f1)" = "$debsha" ] || { echo "deb hash mismatch: $debp" >&2; bad=1; continue; }
  out="results/.rw/files/${pkg}__$(basename "$path")"
  dpkg-deb --fsys-tarfile "$deb" | tar -xO "./$path" > "$out"; chmod 755 "$out"
  [ "$(sha256sum "$out" | cut -d' ' -f1)" = "$sha" ] || { echo "file hash mismatch: $pkg $path" >&2; bad=1; rm -f "$out"; }
done
n=$(ls results/.rw/files | wc -l); want=$(grep -vc '^#' realworld/sources.tsv)
echo "extracted $n of $want" >&2
[ "$bad" -eq 0 ] && [ "$n" -eq "$want" ]
}
