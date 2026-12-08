#!/bin/sh
# Rebuild every result from scratch. Needs: perl, dpkg-deb (to unpack the pinned dpkg .debs), python3 with
# python-debian==1.1.1 (set DC_PY to that interpreter), Go >= 1.24, Rust >= 1.88 (CARGO may point at a wrapper), Node >= 20.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
[ -x tools/dpkg/usr/bin/dpkg-parsechangelog ] || sh tools/get_dpkg.sh
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
(cd js && npm ci --silent >/dev/null 2>&1 || npm install --silent >/dev/null 2>&1)
mkdir -p results
python3 gen_cases.py
python3 ref.py cases.json results/cases.ref.json
python3 libs.py cases.json results/cases.libs.json
python3 analyze.py cases.json results/cases.ref.json results/cases.libs.json results/cases >/dev/null
sh realworld/fetch_sources.sh
python3 realworld/build_cases.py results/.rwcases.json
python3 ref.py results/.rwcases.json results/.rwref.json --no-warnings
python3 libs.py results/.rwcases.json results/.rwlibs.json
python3 analyze.py results/.rwcases.json results/.rwref.json results/.rwlibs.json results/realworld --no-values >/dev/null
python3 realworld/why.py results/.rwref.json results/.rwlibs.json results/realworld.why.txt >/dev/null
rm -rf results/.rw results/.rwcases.json results/.rwref.json results/.rwlibs.json   # changelogs carry maintainer names
{
  echo "dpkg-parsechangelog $(PERL5LIB=tools/dpkg/usr/share/perl5 perl tools/dpkg/usr/bin/dpkg-parsechangelog --version | head -1 | sed 's/.*version //; s/\.$//')"
  echo "python-debian $(${DC_PY:-python3} -c 'import importlib.metadata as m; print(m.version("python-debian"))')"
  echo "pault.ag/go/debian $(cd go && go list -m -f '{{.Version}}' pault.ag/go/debian)"
  echo "debian-changelog (crate) $(grep -A1 'name = "debian-changelog"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "deb-changelog (npm) $(node -p 'require("./js/node_modules/deb-changelog/package.json").version')"
  echo "$(go version | cut -d' ' -f3), node $(node --version), toolchain $("$CARGO" -vV | sed -n 's/^release: //p'), perl $(perl -e 'print $^V'), python $(python3 -c 'import platform; print(platform.python_version())')"
} > results/versions.txt
cat results/cases.report.txt | sed -n '1,8p'; cat results/realworld.report.txt | sed -n '1,8p'
