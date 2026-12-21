#!/bin/sh
# Real-world sample: shallow clones of 20 public GitHub repositories at the commits pinned in realworld/pins.txt.
# From each clone, git itself writes three index files into results/.rw/idx:
#   <repo>.default  the index written by the clone (git checkout)
#   <repo>.v4       after git update-index --index-version 4
#   <repo>.skip     after git update-index --skip-worktree <first path> (version 3)
# realworld/sources.tsv lists repo, commit, variant, sha256 and size of each index file. run_all.sh deletes results/.rw.
set -eu
cd "$(dirname "$0")/.."
rm -rf results/.rw; mkdir -p results/.rw/clones results/.rw/idx
export LC_ALL=C GIT_CONFIG_NOSYSTEM=1
while read -r repo commit; do
  [ -n "$repo" ] || continue
  n=$(echo "$repo" | tr / _)
  d=results/.rw/clones/$n
  git init -q "$d"
  git -C "$d" remote add origin "https://github.com/$repo.git"
  git -C "$d" fetch -q --depth 1 origin "$commit"
  git -C "$d" checkout -q FETCH_HEAD
  test "$(git -C "$d" rev-parse HEAD)" = "$commit"
  cp "$d/.git/index" "results/.rw/idx/$n.default.idx"
  first=$(git -C "$d" ls-files -z | tr '\0' '\n' | head -1)
  git -C "$d" update-index --skip-worktree "$first"; cp "$d/.git/index" "results/.rw/idx/$n.skip.idx"
  git -C "$d" update-index --no-skip-worktree "$first"
  git -C "$d" update-index --index-version 4; cp "$d/.git/index" "results/.rw/idx/$n.v4.idx"
done < realworld/pins.txt
python3 realworld/list_sources.py > realworld/sources.tsv.new
if [ -f realworld/sources.tsv ] && ! cmp -s realworld/sources.tsv realworld/sources.tsv.new; then echo "sources.tsv changed" >&2; fi
mv realworld/sources.tsv.new realworld/sources.tsv
