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
  dest="$OUT_DIR/tmp.srt"
  if curl -sfL --max-time 20 "$url" -o "$dest"; then
    sz=$(wc -c < "$dest" | tr -d ' ')
    # Skip huge files > 500KB to keep runs fast
    if [ "$sz" -gt 0 ] && [ "$sz" -le 500000 ]; then
      i=$((i + 1))
      cid=$(printf "W%03d" "$i")
      mv "$dest" "$OUT_DIR/$cid.srt"
      h=$(sha256sum "$OUT_DIR/$cid.srt" | awk '{print $1}')
      printf "%s\t%s\t%s\t%s\t%s\t%s\n" "$cid" "$repo" "$sha" "$path" "$sz" "$h" >> "$TSV"
    else
      rm -f "$dest"
    fi
  else
    rm -f "$dest"
  fi
done < "$ROOT/realworld/pins.txt"
echo "Fetched $i real-world .srt files into $OUT_DIR"
