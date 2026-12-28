#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-python3}"
NODE_MODULES="${NODE_MODULES:-$ROOT/js/node_modules}"
RW_TMP="$(mktemp -d /tmp/cd-rw.XXXXXX)"
trap 'rm -rf "$RW_TMP"' EXIT

python3 "$ROOT/gen_cases.py" "$ROOT"
mkdir -p "$ROOT/results/fixed" "$RW_TMP/res"

# Fixed cases
(cd "$ROOT/go" && go run main.go "$ROOT/cases.json" "$ROOT/results/fixed/ref.json")
"$PY" "$ROOT/py/run_py.py" "$ROOT/cases.json" "$ROOT/results/fixed"
NODE_PATH="$NODE_MODULES" node "$ROOT/js/run_js.js" "$ROOT/cases.json" "$ROOT/results/fixed"
(cd "$ROOT/rs" && cargo run --quiet -- "$ROOT/cases.json" "$ROOT/results/fixed")

# Real-world sample (raw headers and raw parsed results deleted on exit)
python3 "$ROOT/realworld/fetch_sources.py" "$RW_TMP/rw_cases.json"
(cd "$ROOT/go" && go run main.go "$RW_TMP/rw_cases.json" "$RW_TMP/res/ref.json")
"$PY" "$ROOT/py/run_py.py" "$RW_TMP/rw_cases.json" "$RW_TMP/res"
NODE_PATH="$NODE_MODULES" node "$ROOT/js/run_js.js" "$RW_TMP/rw_cases.json" "$RW_TMP/res"
(cd "$ROOT/rs" && cargo run --quiet -- "$RW_TMP/rw_cases.json" "$RW_TMP/res")

python3 "$ROOT/analyze.py" "$ROOT" "$RW_TMP/res"
