#!/usr/bin/env bash
# Builds the Go and Rust adapters, gets reference relations from maven-artifact 3.9.16 (and 3.8.5, 4.0.0-rc-7) with
# java/Ref.java, runs every library on the fixed cases and on the real-world pairs, classes the results and writes
# results/. Needs JDK 21 and java/lib (./java/get_jars.sh). No other network. Cost: $0.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); cd "$HERE"
PY=${PY:-python3}
python3 gen_cases.py >/dev/null
(cd realworld && python3 build_pairs.py >/dev/null)
mkdir -p results
(cd go && go build -o ../.bin-go .)
(cd rs && cargo build --release --locked -q)
for set in cases:cases.json realworld:realworld/rw_cases.json osv:realworld/osv_cases.json; do
  tag=${set%%:*}; f=${set#*:}
  python3 ref.py "$f" results/.ref.json
  ./.bin-go "$f" results/.go.json
  "$PY" py/run.py "$f" results/.py.json
  (cd js && node run.mjs "../$f" ../results/.js.json)
  ./rs/target/release/maven_versions_rs "$f" results/.rs.json
  python3 - "$tag" <<'PY'
import json, sys
tag = sys.argv[1]; out = {}
for l in ("go", "py", "js", "rs"):
    for lib, m in json.load(open(f"results/.{l}.json")).items(): out.setdefault(lib, {}).update(m)
p = "results/" if tag == "cases" else "results/.tmp-"
json.dump(json.load(open("results/.ref.json")), open(f"{p}{tag}.ref.json", "w"), indent=0, sort_keys=True)
json.dump(out, open(f"{p}{tag}.libs.json", "w"), indent=0, sort_keys=True)
PY
  if [ "$tag" = cases ]; then
    python3 analyze.py "$f" results/cases.ref.json results/cases.libs.json --out results --tag cases > results/cases.txt
  else
    python3 analyze.py "$f" "results/.tmp-$tag.ref.json" "results/.tmp-$tag.libs.json" --out results --tag "$tag" --deviations-only > "results/$tag.txt"
    if [ "$tag" = realworld ]; then python3 latest.py "$f" results/.tmp-realworld.ref.json results/.tmp-realworld.libs.json > results/latest.txt; fi
    rm -f "results/.tmp-$tag.ref.json" "results/.tmp-$tag.libs.json"
  fi
done
rm -f results/.ref.json results/.go.json results/.py.json results/.js.json results/.rs.json realworld/rw_cases.json realworld/osv_cases.json
cat results/cases.txt results/realworld.txt results/osv.txt; head -12 results/latest.txt
{
  echo "python $("$PY" -c 'import sys; print(sys.version.split()[0])')"
  "$PY" -m pip list --format=freeze 2>/dev/null | grep -iE '^univers==' | sed 's/^/pypi /'
  echo "node $(node -v)"; echo "npm maven-artifact-version $(node -e "console.log(require('./js/node_modules/maven-artifact-version/package.json').version)")"
  go version; grep -E '^\s+github.com/(masahiro331|google/osv-scalibr)' go/go.mod | awk '{print "go", $1, $2}'
  rustc --version; awk '$0=="name = \"mvn_version\""{getline; print "crate mvn_version", $3}' rs/Cargo.lock | tr -d '"'
  java -version 2>&1 | head -1; (cd java/lib && sha1sum *.jar)
} > results/versions.txt
