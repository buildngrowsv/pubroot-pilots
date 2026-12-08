#!/bin/sh
# Rebuild every result. Needs: dpkg-deb, curl, python3 (ctypes; the system interpreter is enough for ref.py),
# a Python with pyxdg==0.28 and desktop-entry-lib==5.0 (DE_PY), Go >= 1.24, Rust >= 1.88 (CARGO), Node >= 20.
# Linux x86_64 only: ref.py loads the pinned amd64 GLib.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
[ -f tools/glib/usr/lib/x86_64-linux-gnu/libglib-2.0.so.0 ] || sh tools/get_glib.sh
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
python3 realworld/why.py results/.rwcases.json results/.rwref.json results/.rwlibs.json results/realworld.why.txt >/dev/null
{
  echo "GLib $(python3 -c 'import ctypes; g=ctypes.CDLL("tools/glib/usr/lib/x86_64-linux-gnu/libglib-2.0.so.0"); print(".".join(str(ctypes.c_uint.in_dll(g, n).value) for n in ("glib_major_version","glib_minor_version","glib_micro_version")))') (libglib2.0-0t64 2.84.4-3~deb13u5)"
  ${DE_PY:-python3} -c 'import importlib.metadata as m; print("pyxdg", m.version("pyxdg")); print("desktop-entry-lib", m.version("desktop-entry-lib"))'
  echo "freedesktop-desktop-entry $(grep -A1 'name = "freedesktop-desktop-entry"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "codeberg.org/tslocum/desktop $(cd go && go list -m -f '{{.Version}}' codeberg.org/tslocum/desktop)"
  echo "desktop-entry-parser (npm) $(node -p 'require("./js/node_modules/desktop-entry-parser/package.json").version')"
  echo "$(go version | cut -d' ' -f3), node $(node --version), toolchain $("$CARGO" -vV | sed -n 's/^release: //p'), python $(python3 -c 'import platform; print(platform.python_version())')"
} > results/versions.txt
sed -n '1,9p' results/cases.report.txt; sed -n '1,9p' results/realworld.report.txt
