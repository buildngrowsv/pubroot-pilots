#!/usr/bin/env bash
# Rebuild every result. Needs: git, Go, Node + npm, Rust >= 1.95 (gix-attributes 0.38.0), Python 3 with
# py/requirements.txt, curl. Optional env: GA_PY (python with dulwich/pygit2), CARGO (cargo for Rust >= 1.95).
set -euo pipefail
cd "$(dirname "$0")"
PY=${GA_PY:-python3}; export GA_PY=$PY
CARGO=${CARGO:-cargo}
echo "build adapters" >&2
(cd go && go build -o ../.bin-go .)
(cd js && npm ci --silent >/dev/null)
(cd rs && "$CARGO" build -q --release)
echo "fixed cases" >&2
python3 gen_cases.py >/dev/null
python3 ref.py cases.json results/cases.ref.json
python3 libs.py cases.json results/cases.libs.json
python3 analyze.py cases.json results/cases.ref.json results/cases.libs.json results/cases >/dev/null
echo "real-world sample" >&2
SRC=$(mktemp -d); trap 'rm -rf "$SRC" results/.rw*.json' EXIT
realworld/fetch_sources.sh "$SRC"
python3 realworld/build_cases.py "$SRC" results/.rw_cases.json
python3 ref.py results/.rw_cases.json results/.rw.ref.json
python3 libs.py results/.rw_cases.json results/.rw.libs.json
python3 analyze.py results/.rw_cases.json results/.rw.ref.json results/.rw.libs.json results/realworld --no-values >/dev/null
{
  echo "git: $(git --version | cut -d' ' -f3)"
  echo "dulwich: $($PY -c 'import dulwich;print(".".join(map(str,dulwich.__version__)))')"
  echo "pygit2: $($PY -c 'import pygit2;print(pygit2.__version__, "libgit2", pygit2.LIBGIT2_VERSION)')"
  echo "go-git: $(cd go && go list -m -f '{{.Version}}' github.com/go-git/go-git/v5)"
  echo "gix-attributes: $(grep -A1 'name = "gix-attributes"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "git-attributes (npm): $(node -p 'require("./js/node_modules/git-attributes/package.json").version') (minimatch $(node -p 'require("./js/node_modules/minimatch/package.json").version'))"
  echo "go: $(go version | cut -d' ' -f3) node: $(node -v) toolchain: $("$CARGO" -vV | sed -n "s/^release: //p") python: $($PY -c 'import platform;print(platform.python_version())')"
} > results/versions.txt
echo "done: results/cases.report.txt results/realworld.report.txt" >&2
