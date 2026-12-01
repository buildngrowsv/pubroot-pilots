#!/usr/bin/env bash
# Rebuild every result. Needs: OpenSSH client (ssh -G), unshare (util-linux) with unprivileged user namespaces, Go,
# Node + npm, Rust >= 1.88 (ssh2-config 0.9.0), a JDK, Python 3 with py/requirements.txt, git and curl.
# Optional env: SSHCFG_PY (python with paramiko/asyncssh), CARGO (cargo >= 1.88).
set -euo pipefail
cd "$(dirname "$0")"
PY=${SSHCFG_PY:-python3}; export SSHCFG_PY=$PY
CARGO=${CARGO:-cargo}
echo "build adapters" >&2
(cd go && go build -o ../.bin-go .)
(cd js && npm ci --silent >/dev/null)
(cd rs && "$CARGO" build -q --release)
[ -f java/lib/jsch-2.28.8.jar ] || java/get_jars.sh >&2
javac -d java/build -cp java/lib/jsch-2.28.8.jar java/One.java
echo "fixed cases" >&2
$PY gen_cases.py >/dev/null
$PY ref.py cases.json results/cases.ref.json
$PY libs.py cases.json results/cases.libs.json
$PY analyze.py cases.json results/cases.ref.json results/cases.libs.json results/cases >/dev/null
echo "real-world fixtures" >&2
SRC=$(mktemp -d)
trap 'rm -rf "$SRC"' EXIT
realworld/fetch_sources.sh "$SRC"
$PY realworld/build_cases.py "$SRC" results/.rw_cases.json realworld/sources.tsv
$PY ref.py results/.rw_cases.json results/.rw.ref.json
$PY libs.py results/.rw_cases.json results/.rw.libs.json
$PY analyze.py results/.rw_cases.json results/.rw.ref.json results/.rw.libs.json results/realworld --no-values >/dev/null
rm -f results/.rw_cases.json results/.rw.ref.json results/.rw.libs.json
{
  echo "openssh: $(ssh -V 2>&1)"
  echo "paramiko: $($PY -c 'import paramiko;print(paramiko.__version__)')"
  echo "asyncssh: $($PY -c 'import asyncssh;print(asyncssh.__version__)')"
  echo "kevinburke/ssh_config: $(cd go && go list -m -f '{{.Version}}' github.com/kevinburke/ssh_config)"
  echo "ssh-config (npm): $(node -p 'require("./js/node_modules/ssh-config/package.json").version')"
  echo "ssh2-config: $(grep -A1 'name = "ssh2-config"' rs/Cargo.lock | sed -n 's/version = "\(.*\)"/\1/p')"
  echo "jsch: 2.28.8 ($(sha1sum java/lib/jsch-2.28.8.jar | cut -c1-40))"
  echo "go: $(go version | cut -d' ' -f3) node: $(node -v) rustc: $("${CARGO%cargo}rustc" --version 2>/dev/null | cut -d' ' -f2) java: $(java -version 2>&1 | head -1 | cut -d'"' -f2)"
} > results/versions.txt
echo "done: results/cases.report.txt results/realworld.report.txt" >&2
