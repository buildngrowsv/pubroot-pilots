#!/bin/sh
# Rebuild every result. Needs: Linux x86_64 with glibc (results were made with Debian trixie glibc 2.41), gcc,
# dpkg-deb, curl, python3 with python-dateutil 4.0.0 (TZ_PY), Go >= 1.24, Rust >= 1.88 (CARGO).
set -eu
cd "$(dirname "$0")"
CARGO=${CARGO:-cargo}
TZ_PY=${TZ_PY:-python3}; export TZ_PY
(cd go && go build -o ../.bin-go .)
(cd rs && "$CARGO" build -q --release)
mkdir -p results
python3 gen_cases.py >/dev/null
python3 ref.py cases.json results/cases.ref.json
python3 libs.py cases.json results/cases.ref.json results/.raw
python3 analyze.py cases.json results/cases.ref.json results/.raw results/cases
sh realworld/fetch_sources.sh
for S in tzdata posix_tz_db; do
  python3 realworld/build_cases.py "$S" "results/.rw/$S.cases.json"
  python3 ref.py "results/.rw/$S.cases.json" "results/.rw/$S.ref.json"
  python3 libs.py "results/.rw/$S.cases.json" "results/.rw/$S.ref.json" results/.raw
  HIDE_TZ=1 python3 analyze.py "results/.rw/$S.cases.json" "results/.rw/$S.ref.json" results/.raw "results/realworld-$S"
done
rm -rf results/.rw results/.raw results/cases.ref.json
{
  echo "reference: $(ldd --version | head -1)"
  "$TZ_PY" -c 'import dateutil, platform; print("python-dateutil", dateutil.__version__); print("zoneinfo: CPython", platform.python_version())'
  echo "Go time: $(go version | cut -d' ' -f3)"
  for c in tz-rs jiff; do echo "$c (Rust) $(grep -A1 "^name = \"$c\"$" rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"; done
  echo "rust $("$CARGO" -vV | sed -n 's/^release: //p')"
} > results/versions.txt
sed -n '1,8p' results/cases.report.txt; sed -n '1,8p' results/realworld-tzdata.report.txt; sed -n '1,8p' results/realworld-posix_tz_db.report.txt
