#!/bin/sh
# Rebuild every result. Needs: Linux x86_64, GNU ar 2.44 (reference; AR), python3 with unix-ar 0.2.1, arpy 2.4.0, ar 1.0.1 and
# archivey 0.6.2 (PY), Go, Rust (CARGO), Node.js with js/node_modules (npm ci in js/); network for realworld/fetch_sources.sh.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
PY=${PY:-python3}
export AR=${AR:-ar}
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
mkdir -p results
python3 gen_cases.py >/dev/null
ls cases/*.a | sort > results/.list
realpath cases/*.a | sort > results/.listabs
python3 ref.py results/.list results/cases.ref.json
LIBS='["unix-ar 0.2.1", "arpy 2.4.0", "ar 1.0.1 (Python)", "archivey 0.6.2", "blakesmith/ar (Go)", "anchore/ar v0.1.0", "ar 0.9.0 (Rust)", "ar-async 0.1.4"]'
run_libs() {
  raw=$3
  mkdir -p "$raw"
  "$PY" py/adapt.py unix_ar "$1" "$raw/lib0.json" 2>/dev/null
  "$PY" py/adapt.py arpy "$1" "$raw/lib1.json" 2>/dev/null
  "$PY" py/adapt.py ar "$1" "$raw/lib2.json" 2>/dev/null
  "$PY" py/adapt.py archivey "$1" "$raw/lib3.json" 2>/dev/null
  ./.bin-go blakesmith "$1" "$raw/lib4.json"
  ./.bin-go anchore "$1" "$raw/lib5.json"
  # the Rust ar crate panics on one malformed long-name offset, so it is run once per archive
  : > "$raw/rs.parts"
  for f in $(cat "$1"); do
    echo "$f" > "$raw/one.list"
    rm -f "$raw/one.json"
    if ./rs/target/release/arprobe "$raw/one.list" "$raw/one.json" 2>/dev/null; then sed '1d;$d' "$raw/one.json" | sed 's/,$//' >> "$raw/rs.parts"; echo >> "$raw/rs.parts"
    else printf '"%s": {"status": "crash", "error": "panic", "entries": []}\n' "$f" >> "$raw/rs.parts"; fi
  done
  python3 -c 'import json,sys
d=json.loads("{" + ",".join(l.strip().rstrip(",") for l in open(sys.argv[1]) if l.strip()) + "}")
json.dump(d, open(sys.argv[2], "w"))' "$raw/rs.parts" "$raw/lib6.json"
  # ar-async is run once per archive: on some malformed archives it throws an uncaught exception
  js/run_each.sh "$2" "$raw/lib7.json"
  echo "$LIBS" > "$raw/libs.json"
}
run_libs results/.list results/.listabs results/.raw
python3 analyze.py cases.json results/cases.ref.json results/.raw results/cases
sh realworld/fetch_sources.sh
ls results/.rw/cases/*.deb | sort > results/.rw/reflist; python3 ref.py results/.rw/reflist results/.rw/realworld.ref.json
ls results/.rw/cases/*.deb | sort > results/.rw/list.txt
realpath results/.rw/cases/*.deb | sort > results/.rw/listabs.txt
run_libs results/.rw/list.txt results/.rw/listabs.txt results/.rw/raw
python3 analyze.py results/.rw/realworld.cases.json results/.rw/realworld.ref.json results/.rw/raw results/realworld hide
cmp results/.rw/sources.tsv realworld/sources.tsv
rm -rf results/.rw results/.raw results/.list results/.listabs results/cases.ref.json
{
  echo "reference: $($AR --version | head -1)"
  "$PY" -c 'import importlib.metadata as m; print("unix-ar", m.version("unix-ar")); print("arpy", m.version("arpy")); print("ar (Python)", m.version("ar")); print("archivey", m.version("archivey"))'
  echo "blakesmith/ar v0.0.0-20190502131153-809d4375e1fb; anchore/ar v0.1.0; $(go version | cut -d' ' -f3)"
  echo "ar (Rust) $(grep -A1 '^name = "ar"$' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p'); rustc $("$CARGO" -vV | sed -n 's/^release: //p')"
  echo "ar-async $(node -p 'require("./js/node_modules/ar-async/package.json").version'); node $(node --version)"
} > results/versions.txt
tail -8 results/cases.report.txt; tail -8 results/realworld.report.txt
