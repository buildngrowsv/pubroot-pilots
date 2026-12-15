#!/bin/sh
# Download the debian.tar.xz files listed in sources.tsv from deb.debian.org into results/.rw/tars/, check each
# sha256, extract the listed patch into results/.rw/files/ and check its sha256. Exits non-zero if anything is
# missing or differs. Both directories are git-ignored and deleted by run_all.sh: patch headers carry author names
# and addresses, so only the list and hashes are kept in this repository.
set -eu
cd "$(dirname "$0")/.."
mkdir -p results/.rw/tars results/.rw/files
bad=0
grep -v '^#' realworld/sources.tsv | {
while IFS="$(printf '\t')" read -r pkg ver tarp tarsha path sha size; do
  tar="results/.rw/tars/$(basename "$tarp")"
  if [ ! -f "$tar" ] || [ "$(sha256sum "$tar" | cut -d' ' -f1)" != "$tarsha" ]; then
    curl -fsS --retry 6 --retry-all-errors --retry-delay 3 -o "$tar" "https://deb.debian.org/debian/$tarp" || { echo "fetch failed: $tarp" >&2; bad=1; continue; }
  fi
  [ "$(sha256sum "$tar" | cut -d' ' -f1)" = "$tarsha" ] || { echo "tar hash mismatch: $tarp" >&2; bad=1; continue; }
  out="results/.rw/files/$pkg.patch"
  python3 -c 'import sys, tarfile; sys.stdout.buffer.write(tarfile.open(sys.argv[1], "r:xz").extractfile(sys.argv[2]).read())' "$tar" "$path" > "$out"
  [ "$(sha256sum "$out" | cut -d' ' -f1)" = "$sha" ] || { echo "file hash mismatch: $pkg $path" >&2; bad=1; rm -f "$out"; }
done
n=$(ls results/.rw/files | wc -l); want=$(grep -vc '^#' realworld/sources.tsv)
echo "extracted $n of $want" >&2
[ "$bad" -eq 0 ] && [ "$n" -eq "$want" ]
}
