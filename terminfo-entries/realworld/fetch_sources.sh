#!/bin/sh
# Download the pinned Debian trixie ncurses-term and ncurses-base packages (ncurses 6.5+20250216-2), check their
# SHA-256, extract every compiled terminfo entry into results/.rw and write realworld/sources.tsv
# (path inside the package, sha256, size) for the unique files. run_all.sh deletes results/.rw afterwards.
set -eu
cd "$(dirname "$0")/.."
mkdir -p results/.rw/debs results/.rw/x
while read -r pkg sha; do
  f=results/.rw/debs/$pkg.deb
  curl -sSf -o "$f" "https://deb.debian.org/debian/pool/main/n/ncurses/$pkg""_6.5%2B20250216-2_all.deb"
  echo "$sha  $f" | sha256sum -c --quiet
  dpkg-deb -x "$f" results/.rw/x
done < realworld/debs.sha256
python3 realworld/list_sources.py results/.rw/x > realworld/sources.tsv.new
if [ -f realworld/sources.tsv ] && ! cmp -s realworld/sources.tsv realworld/sources.tsv.new; then echo "sources.tsv changed" >&2; fi
mv realworld/sources.tsv.new realworld/sources.tsv
