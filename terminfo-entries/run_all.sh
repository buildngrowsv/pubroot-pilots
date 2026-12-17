#!/bin/sh
# Rebuild every result. Needs: Linux x86_64 with ncurses 6.5 libtinfo.so.6 and infocmp (Debian trixie
# libtinfo6/ncurses-bin 6.5+20250216-2), dpkg-deb, curl, python3, Go >= 1.24, Rust >= 1.88 (CARGO), Node >= 20.
# cases.json is committed; gen_cases.py (which needs tic) only regenerates it when REGEN=1.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
(cd js && npm ci --silent >/dev/null 2>&1 || npm install --silent >/dev/null 2>&1)
mkdir -p results
if [ "${REGEN:-0}" = 1 ]; then python3 tools/caps.py; python3 gen_cases.py >/dev/null; fi
python3 ref.py cases.json results/cases.ref.json
python3 libs.py cases.json results/cases.ref.json results/cases.libs.json
python3 analyze.py cases.json results/cases.ref.json results/cases.libs.json results/cases
sh realworld/fetch_sources.sh
python3 realworld/build_cases.py results/.rwcases.json
python3 ref.py results/.rwcases.json results/.rwref.json
python3 libs.py results/.rwcases.json results/.rwref.json results/.rwlibs.json
python3 analyze.py --no-values results/.rwcases.json results/.rwref.json results/.rwlibs.json results/realworld
python3 realworld/stats.py results/.rwcases.json results/.rwref.json > results/realworld.stats.txt
rm -rf results/.rw results/.rwcases.json results/.rwref.json results/.rwlibs.json
{
  echo "reference: ncurses $(infocmp -V | sed 's/ncurses //') libtinfo.so.6 (Debian libtinfo6 $(dpkg-query -W -f '${Version}' libtinfo6 2>/dev/null || echo '?'))"
  for c in term terminfo termini terminfo-lean; do echo "$c (Rust) $(grep -A1 "^name = \"$c\"$" rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"; done
  echo "github.com/xo/terminfo $(cd go && go list -m -f '{{.Version}}' github.com/xo/terminfo)"
  echo "github.com/Nvveen/Gotty $(cd go && go list -m -f '{{.Version}}' github.com/Nvveen/Gotty)"
  echo "blessed (npm) $(node -p 'require("./js/node_modules/blessed/package.json").version')"
  echo "$(go version | cut -d' ' -f3), node $(node --version), rust $("$CARGO" -vV | sed -n 's/^release: //p'), python $(python3 -c 'import platform; print(platform.python_version())')"
} > results/versions.txt
sed -n '1,9p' results/cases.report.txt; sed -n '1,9p' results/realworld.report.txt
