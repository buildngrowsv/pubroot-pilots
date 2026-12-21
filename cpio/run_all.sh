#!/bin/sh
# Rebuild every result. Needs: Linux x86_64, GNU cpio 2.15 (reference; CPIO), python3 with pycpio 1.7.0, archivey 0.6.2 and
# fs-explorer 0.5.0 (PY), Go, Rust (CARGO), Node.js with js/node_modules (npm ci in js/).
# Real-world sample: RPM2CPIO (rpm2cpio from rpm 4.20.1) and zstd's unzstd on PATH; network for realworld/fetch_sources.sh.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
PY=${PY:-python3}
CPIO=${CPIO:-cpio}
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
mkdir -p results
python3 gen_cases.py >/dev/null
ls cases/*.cpio | sort > results/.list
python3 ref.py cases.json cases results/cases.ref.json "$CPIO"
LIBS='["pycpio 1.7.0", "archivey 0.6.2", "fs-explorer 0.5.0", "cavaliergopher/cpio v1.0.1", "aibor/cpio v0.1.0", "cpio 0.5.0 (Rust)", "cpio_reader 0.1.2", "cpio-stream 1.4.3", "node-cpio 1.0.0"]'
run_libs() {
  raw=$2
  mkdir -p "$raw"
  "$PY" py/adapt.py pycpio "$1" "$raw/lib0.json" 2>/dev/null
  "$PY" py/adapt.py archivey "$1" "$raw/lib1.json" 2>/dev/null
  "$PY" py/adapt.py fs_explorer "$1" "$raw/lib2.json" 2>/dev/null
  ./.bin-go cavalier "$1" "$raw/lib3.json"
  ./.bin-go aibor "$1" "$raw/lib4.json"
  ./rs/target/release/rs cpio "$1" "$raw/lib5.json"
  ./rs/target/release/rs cpio_reader "$1" "$raw/lib6.json"
  # cpio-stream is run once per archive: on some truncated archives it ends without producing a result
  : > "$raw/cs.parts"
  for f in $(cat "$1"); do
    echo "$f" > "$raw/one.list"
    rm -f "$raw/one.json"
    timeout 60 node js/adapt.js cpio-stream "$raw/one.list" "$raw/one.json" >/dev/null 2>&1 || true
    if [ -s "$raw/one.json" ]; then cat "$raw/one.json" >> "$raw/cs.parts"; echo >> "$raw/cs.parts"
    else printf '{"%s": {"status": "crash", "error": "no output (process ended without a result)", "entries": []}}\n' "$f" >> "$raw/cs.parts"; fi
  done
  python3 -c 'import json,sys
out={}
for l in open(sys.argv[1]):
  out.update(json.loads(l))
json.dump(out, open(sys.argv[2], "w"))' "$raw/cs.parts" "$raw/lib7.json"
  node js/adapt.js node-cpio "$1" "$raw/lib8.json"
  echo "$LIBS" > "$raw/libs.json"
}
run_libs results/.list results/.raw
python3 analyze.py cases.json results/cases.ref.json results/.raw results/cases
sh realworld/fetch_sources.sh
python3 ref.py results/.rw/realworld.cases.json results/.rw/cases results/.rw/realworld.ref.json "$CPIO"
ls results/.rw/cases/*.cpio | sort > results/.rw/list.txt
run_libs results/.rw/list.txt results/.rw/raw
python3 analyze.py results/.rw/realworld.cases.json results/.rw/realworld.ref.json results/.rw/raw results/realworld hide
cmp results/.rw/sources.tsv realworld/sources.tsv
rm -rf results/.rw results/.raw results/.list results/cases.ref.json
{
  echo "reference: $($CPIO --version | head -1)"
  "$PY" -c 'import importlib.metadata as m; print("pycpio", m.version("pycpio"), "(zenlib", m.version("zenlib"), ")"); print("archivey", m.version("archivey")); print("fs-explorer", m.version("fs-explorer"))'
  echo "cavaliergopher/cpio v1.0.1; aibor/cpio v0.1.0; $(go version | cut -d' ' -f3)"
  echo "cpio (Rust) $(grep -A1 '^name = "cpio"$' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p'); cpio_reader $(grep -A1 '^name = "cpio_reader"$' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p'); rustc $("$CARGO" -vV | sed -n 's/^release: //p')"
  echo "cpio-stream $(node -p 'require("./js/node_modules/cpio-stream/package.json").version'); node-cpio $(node -p 'require("./js/node_modules/cpio/package.json").version'); node $(node --version)"
} > results/versions.txt
tail -9 results/cases.report.txt; tail -9 results/realworld.report.txt
