#!/usr/bin/env bash
# Builds the Go and Rust adapters, gets the reference relation of every pair from dpkg, rpm and apk.static, runs every
# library, classes the results and writes results/. Needs dpkg (Debian 13: 1.22.22), rpm (4.20.1) and tools/apk.static
# (./get_apk_static.sh). No other network. Cost: $0.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); cd "$HERE"
PY=${PY:-python3}; export APK=${APK:-$HERE/tools/apk.static}
python3 gen_cases.py >/dev/null
mkdir -p results
(cd go && go build -o ../.bin-go .)
(cd rs && cargo build --release --locked -q)
for set in cases:cases.json realworld:realworld/rw_cases.json upgrades:realworld/up_cases.json; do
  tag=${set%%:*}; f=${set#*:}
  python3 ref.py "$f" results/.ref.json
  ./.bin-go "$f" results/.go.json
  "$PY" py/run.py "$f" results/.py.json
  (cd js && node run.mjs "../$f" ../results/.js.json)
  ./rs/target/release/distro_versions_rs "$f" results/.rs.json
  python3 - "$tag" <<'PY'
import json, sys
tag = sys.argv[1]; out = {}
for l in ("go", "py", "js", "rs"):
    for lib, m in json.load(open(f"results/.{l}.json")).items(): out.setdefault(lib, {}).update(m)
# full answer files are kept for the fixed cases only; the real-world sets keep the summary and the deviation rows
p = "results/" if tag == "cases" else "results/.tmp-"
json.dump(json.load(open("results/.ref.json")), open(f"{p}{tag}.ref.json", "w"), indent=0, sort_keys=True)
json.dump(out, open(f"{p}{tag}.libs.json", "w"), indent=0, sort_keys=True)
PY
  if [ "$tag" = cases ]; then
    python3 analyze.py "$f" results/cases.ref.json results/cases.libs.json --out results --tag cases > results/cases.txt
  else
    python3 analyze.py "$f" "results/.tmp-$tag.ref.json" "results/.tmp-$tag.libs.json" --out results --tag "$tag" --deviations-only > "results/$tag.txt"
    rm -f "results/.tmp-$tag.ref.json" "results/.tmp-$tag.libs.json"
  fi
done
rm -f results/.ref.json results/.go.json results/.py.json results/.js.json results/.rs.json
cat results/cases.txt results/realworld.txt results/upgrades.txt
{
  echo "python $("$PY" -c 'import sys; print(sys.version.split()[0])')"
  "$PY" -m pip list --format=freeze 2>/dev/null | grep -iE '^(univers|python-debian|rpm[-_]vercmp)==' | sed 's/^/pypi /'
  echo "node $(node -v)"; echo "npm deb-version-compare $(node -e "console.log(require('./js/node_modules/deb-version-compare/package.json').version)")"
  go version; grep -E '^\s+github.com/(knqyf263|google/osv-scalibr|cavaliergopher|sassoftware)' go/go.mod | awk '{print "go", $1, $2}'
  rustc --version; for c in debversion rpm-version; do awk -v n="$c" '$0=="name = \""n"\""{getline; print "crate", n, $3}' rs/Cargo.lock | tr -d '"'; done
  dpkg --version | head -1; rpm --version; "$APK" --version
} > results/versions.txt
