#!/bin/sh
# Rebuild every result. Needs: git, curl, python3, a Python with unidiff==1.0.1 and whatthepatch==1.0.7
# (UD_PY), Go >= 1.24, Rust >= 1.88 (CARGO), Node >= 20.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
(cd js && npm ci --silent >/dev/null 2>&1 || npm install --silent >/dev/null 2>&1)
mkdir -p results
python3 gen_cases.py >/dev/null
python3 ref.py cases.json results/cases.ref.json 2>/dev/null
python3 libs.py cases.json results/cases.libs.json
python3 analyze.py cases.json results/cases.ref.json results/cases.libs.json results/cases >/dev/null
sh realworld/fetch_sources.sh
python3 realworld/build_cases.py results/.rwcases.json
python3 ref.py results/.rwcases.json results/.rwref.json 2>/dev/null
python3 libs.py results/.rwcases.json results/.rwlibs.json
python3 analyze.py --no-values results/.rwcases.json results/.rwref.json results/.rwlibs.json results/realworld >/dev/null
python3 realworld/why.py results/.rwcases.json results/.rwref.json results/realworld.summary.json results/realworld.why.txt >/dev/null
rm -rf results/.rw results/.rwcases.json results/.rwref.json results/.rwlibs.json
{
  echo "git $(git --version | sed 's/git version //') (git apply --numstat -z, --summary)"
  ${UD_PY:-python3} -c 'import importlib.metadata as m; print("unidiff", m.version("unidiff")); print("whatthepatch", m.version("whatthepatch"))'
  echo "parse-diff (npm) $(node -p 'require("./js/node_modules/parse-diff/package.json").version')"
  echo "diff (npm, jsdiff) $(node -p 'require("./js/node_modules/diff/package.json").version')"
  echo "github.com/bluekeyes/go-gitdiff $(cd go && go list -m -f '{{.Version}}' github.com/bluekeyes/go-gitdiff)"
  echo "github.com/sourcegraph/go-diff $(cd go && go list -m -f '{{.Version}}' github.com/sourcegraph/go-diff)"
  echo "patch (Rust) $(grep -A1 '^name = "patch"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "unidiff (Rust) $(grep -A1 '^name = "unidiff"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "$(go version | cut -d' ' -f3), node $(node --version), toolchain $("$CARGO" -vV | sed -n 's/^release: //p'), python $(python3 -c 'import platform; print(platform.python_version())')"
} > results/versions.txt
sed -n '1,13p' results/cases.report.txt; sed -n '1,13p' results/realworld.report.txt
