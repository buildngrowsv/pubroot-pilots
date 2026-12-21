#!/bin/sh
# Rebuild every result. Needs: Linux x86_64, git 2.47 (reference), python3, Go, Rust (CARGO), Node.js.
# Python libraries come from PY (a venv with dulwich 1.2.22, GitPython 3.2.1, pygit2 1.21.1); JS from js/node_modules
# (npm ci in js/). Network is needed once for realworld/fetch_sources.sh (20 pinned GitHub clones).
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
PY=${PY:-python3}
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
mkdir -p results
python3 gen_cases.py >/dev/null
ls cases/*.idx > results/.list
python3 ref.py cases.json cases results/cases.ref.json
run_libs() {
  "$PY" py/adapt.py dulwich "$1" results/.raw/lib0.json
  "$PY" py/adapt.py gitpython "$1" results/.raw/lib1.json
  "$PY" py/adapt.py pygit2 "$1" results/.raw/lib2.json
  ./.bin-go "$1" results/.raw/lib3.json
  rs/target/release/rs "$1" results/.raw/lib4.json
  node js/adapt.js "$1" results/.raw/lib5.json
  echo '["dulwich 1.2.22", "GitPython 3.2.1", "pygit2 1.21.1 (libgit2 1.9.8)", "go-git v5.19.5", "gix-index 0.47.0", "isomorphic-git 1.45.14"]' > results/.raw/libs.json
}
mkdir -p results/.raw
run_libs results/.list
python3 analyze.py cases.json results/cases.ref.json results/.raw results/cases
sh realworld/fetch_sources.sh
python3 realworld/build_cases.py
python3 ref.py results/.rw/realworld.cases.json results/.rw/cases results/.rw/realworld.ref.json
ls results/.rw/cases/*.idx > results/.rw/list.txt
run_libs results/.rw/list.txt
python3 analyze.py results/.rw/realworld.cases.json results/.rw/realworld.ref.json results/.raw results/realworld hide
rm -rf results/.rw results/.raw results/.list results/cases.ref.json
{
  echo "reference: $(git --version)"
  "$PY" -c 'import dulwich, git, pygit2; print("dulwich", ".".join(map(str, dulwich.__version__))); print("GitPython", git.__version__); print("pygit2", pygit2.__version__, "libgit2", pygit2.LIBGIT2_VERSION)'
  echo "go-git v5.19.5; $(go version | cut -d' ' -f3)"
  echo "gix-index $(grep -A1 '^name = "gix-index"$' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p'); rustc $("$CARGO" -vV | sed -n 's/^release: //p')"
  echo "isomorphic-git $(node -p 'require("./js/node_modules/isomorphic-git/package.json").version'); node $(node --version)"
} > results/versions.txt
tail -8 results/cases.report.txt; tail -8 results/realworld.report.txt
