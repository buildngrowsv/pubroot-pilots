#!/bin/sh
# Rebuild every result. Needs: dpkg-deb, curl, python3 (ctypes; the system interpreter is enough for ref.py),
# a Python with polib==1.2.0 and babel==2.19.0 (PO_PY), Go >= 1.24, Rust >= 1.88 (CARGO), Node >= 20.
# Linux x86_64 only: ref.py loads the pinned amd64 libgettextpo.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
[ -f tools/gettext/usr/lib/x86_64-linux-gnu/libgettextpo.so.0 ] || sh tools/get_gettext.sh
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
(cd js && npm ci --silent >/dev/null 2>&1 || npm install --silent >/dev/null 2>&1)
mkdir -p results
python3 gen_cases.py >/dev/null
python3 ref.py cases.json results/cases.ref.json
python3 libs.py cases.json results/cases.libs.json
python3 analyze.py cases.json results/cases.ref.json results/cases.libs.json results/cases >/dev/null
sh realworld/fetch_sources.sh
python3 realworld/build_cases.py results/.rwcases.json
python3 ref.py results/.rwcases.json results/.rwref.json
python3 libs.py results/.rwcases.json results/.rwlibs.json
python3 analyze.py results/.rwcases.json results/.rwref.json results/.rwlibs.json results/realworld --no-values >/dev/null
python3 realworld/why.py results/.rwcases.json results/.rwref.json results/.rwlibs.json results/realworld.summary.json results/realworld.why.txt >/dev/null
rm -rf results/.rw results/.rwcases.json results/.rwref.json results/.rwlibs.json   # PO files carry translator names
{
  echo "GNU gettext $(LD_LIBRARY_PATH=tools/gettext/usr/lib/x86_64-linux-gnu tools/gettext/usr/bin/msgfmt --version | head -1 | sed 's/.* //') (gettext 0.23.1-2, libgettextpo0 0.23.1-2, Debian trixie)"
  ${PO_PY:-python3} -c 'import importlib.metadata as m; print("polib", m.version("polib")); print("Babel", m.version("babel"))'
  echo "gettext-parser (npm) $(node -p 'require("./js/node_modules/gettext-parser/package.json").version')"
  echo "pofile (npm) $(node -p 'require("./js/node_modules/pofile/package.json").version')"
  echo "github.com/leonelquinteros/gotext $(cd go && go list -m -f '{{.Version}}' github.com/leonelquinteros/gotext)"
  echo "github.com/chai2010/gettext-go $(cd go && go list -m -f '{{.Version}}' github.com/chai2010/gettext-go)"
  echo "polib (Rust) $(grep -A1 'name = "polib"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "$(go version | cut -d' ' -f3), node $(node --version), toolchain $("$CARGO" -vV | sed -n 's/^release: //p'), python $(python3 -c 'import platform; print(platform.python_version())')"
} > results/versions.txt
sed -n '1,11p' results/cases.report.txt; sed -n '1,11p' results/realworld.report.txt
