#!/bin/sh
# Download the scripts listed in sources_gh.tsv from raw.githubusercontent.com at the listed commit into
# results/.rwgh/files/ (mode 755) and check each sha256. Exits non-zero if anything is missing or differs. The
# directory is git-ignored and deleted by run_all.sh: only the list and hashes are kept in this repository.
set -eu
cd "$(dirname "$0")/.."
mkdir -p results/.rwgh/files
bad=0
grep -v '^#' realworld/sources_gh.tsv | {
while IFS="$(printf '\t')" read -r repo commit path sha; do
  out="results/.rwgh/files/$(printf '%s' "$repo/$path" | sha1sum | cut -c1-16)"
  enc=$(python3 -c 'import sys,urllib.parse; print(urllib.parse.quote(sys.argv[1]))' "$path")
  curl -fsS --retry 6 --retry-all-errors --retry-delay 3 -o "$out" "https://raw.githubusercontent.com/$repo/$commit/$enc" || { echo "fetch failed: $repo $path" >&2; bad=1; continue; }
  chmod 755 "$out"
  [ "$(sha256sum "$out" | cut -d' ' -f1)" = "$sha" ] || { echo "file hash mismatch: $repo $path" >&2; bad=1; rm -f "$out"; }
done
n=$(ls results/.rwgh/files | wc -l); want=$(grep -vc '^#' realworld/sources_gh.tsv)
echo "fetched $n of $want" >&2
[ "$bad" -eq 0 ] && [ "$n" -eq "$want" ]
}
