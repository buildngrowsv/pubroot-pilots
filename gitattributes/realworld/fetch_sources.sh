#!/usr/bin/env bash
# Download every attribute file listed in sources.tsv at its pinned commit into DIR/<owner>__<repo>/<path> and check
# its Git blob id. Usage: fetch_sources.sh DIR. Fails on any mismatch.
set -euo pipefail
out=$1; here=$(cd "$(dirname "$0")" && pwd)
tail -n +2 "$here/sources.tsv" | while IFS=$'\t' read -r repo commit path blob; do
  dst="$out/${repo//\//__}/$path"; mkdir -p "$(dirname "$dst")"
  for i in 1 2 3; do curl -fsSL "https://raw.githubusercontent.com/$repo/$commit/$path" -o "$dst" && break; sleep 2; done
  got=$(cd / && git hash-object --no-filters "$dst")
  [ "$got" = "$blob" ] || { echo "blob mismatch $repo $path: $got != $blob" >&2; exit 1; }
done
echo "fetched $(($(wc -l < "$here/sources.tsv") - 1)) attribute files" >&2
