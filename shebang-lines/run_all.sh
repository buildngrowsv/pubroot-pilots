#!/bin/sh
# Rebuild every result. Needs: Linux x86_64 with unprivileged user namespaces (unshare -r -m -p), dpkg-deb, curl,
# python3, a Python with identify==2.6.20 (SB_PY), Go >= 1.24, Rust >= 1.88 (CARGO), Node >= 20.
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
[ -f tools/root-src/usr/bin/env ] || sh tools/get_tools.sh
(cd probe && CGO_ENABLED=0 go build -trimpath -o ../.probe .)
(cd runner && CGO_ENABLED=0 go build -trimpath -o ../.runner .)
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
(cd js && npm ci --silent >/dev/null 2>&1 || npm install --silent >/dev/null 2>&1)
mkdir -p results
python3 gen_cases.py >/dev/null
python3 ref.py cases.json results/cases.ref.json 2>/dev/null
python3 libs.py cases.json results/cases.ref.json results/cases.libs.json
python3 analyze.py cases.json results/cases.ref.json results/cases.libs.json results/cases >/dev/null
sh realworld/fetch_sources.sh
sh realworld/fetch_sources_gh.sh
for S in debian:realworld github:realworld-gh; do
  set=${S%%:*}; out=${S#*:}
  python3 realworld/build_cases.py "$set" results/.rwcases.json
  python3 ref.py results/.rwcases.json results/.rwref.json 2>/dev/null
  python3 libs.py results/.rwcases.json results/.rwref.json results/.rwlibs.json
  python3 analyze.py --no-values results/.rwcases.json results/.rwref.json results/.rwlibs.json "results/$out" >/dev/null
  python3 realworld/why.py results/.rwcases.json results/.rwref.json "results/$out.summary.json" "results/$out.why.txt" >/dev/null
done
rm -rf results/.rw results/.rwgh results/.rwcases.json results/.rwref.json results/.rwlibs.json
{
  echo "Linux $(uname -r) (kernel binfmt_script), GNU coreutils env $(tools/root-src/usr/bin/env --version | head -1 | sed 's/.* //') (coreutils 9.7-3, libc6 2.41-12+deb13u5, Debian trixie)"
  ${SB_PY:-python3} -c 'import importlib.metadata as m; print("identify", m.version("identify"))'
  echo "file-identify (Rust) $(grep -A1 'name = "file-identify"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "shebang-command (npm) $(node -p 'require("./js/node_modules/shebang-command/package.json").version')"
  echo "mvdan.cc/sh/v3 $(cd go && go list -m -f '{{.Version}}' mvdan.cc/sh/v3)"
  echo "github.com/go-enry/go-enry/v2 $(cd go && go list -m -f '{{.Version}}' github.com/go-enry/go-enry/v2)"
  echo "$(go version | cut -d' ' -f3), node $(node --version), toolchain $("$CARGO" -vV | sed -n 's/^release: //p'), python $(python3 -c 'import platform; print(platform.python_version())')"
} > results/versions.txt
sed -n '1,9p' results/cases.report.txt; sed -n '1,9p' results/realworld.report.txt; sed -n '1,9p' results/realworld-gh.report.txt
