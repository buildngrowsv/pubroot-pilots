#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${1:?usage: fetch_sources.sh <tmp_dir>}"
mkdir -p "$OUT_DIR"
TSV="$ROOT/realworld/sources.tsv"
printf "id\trepo\tcommit\tpath\tbytes\tsha256\n" > "$TSV"
i=0
while IFS=$'\t' read -r repo sha path url; do
  [ -n "$repo" ] || continue
  i=$((i + 1))
  cid=$(printf "W%03d" "$i")
  dest="$OUT_DIR/$cid.fstab"
  if curl -sfL --max-time 20 "$url" -o "$dest"; then
    sz=$(wc -c < "$dest" | tr -d ' ')
    h=$(sha256sum "$dest" | awk '{print $1}')
    printf "%s\t%s\t%s\t%s\t%s\t%s\n" "$cid" "$repo" "$sha" "$path" "$sz" "$h" >> "$TSV"
  else
    rm -f "$dest"
  fi
done < "$ROOT/realworld/pins.txt"
echo "Fetched $i real-world fstab files into $OUT_DIR (hashes recorded in $TSV)"
