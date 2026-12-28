#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
PY="${PY:-python3}"
NODE_MODULES="${NODE_MODULES:-$ROOT/js/node_modules}"
RW_TMP="$(mktemp -d /tmp/srt-rw.XXXXXX)"
trap 'rm -rf "$RW_TMP"' EXIT

python3 "$ROOT/gen_cases.py" "$ROOT"
mkdir -p "$ROOT/results/fixed" "$RW_TMP/files" "$RW_TMP/res"

# Fixed cases
python3 "$ROOT/ref.py" "$ROOT/cases" "$ROOT/results/fixed/ref.json"
"$PY" "$ROOT/py/run_py.py" "$ROOT/cases" "$ROOT/results/fixed"
NODE_PATH="$NODE_MODULES" node "$ROOT/js/run_js.js" "$ROOT/cases" "$ROOT/results/fixed"
(cd "$ROOT/go" && go run main.go "$ROOT/cases" "$ROOT/results/fixed")
(cd "$ROOT/rs" && cargo run --quiet -- "$ROOT/cases" "$ROOT/results/fixed")

# Real-world sample (raw .srt files & raw parsed cues deleted on exit)
bash "$ROOT/realworld/fetch_sources.sh" "$RW_TMP/files"
python3 "$ROOT/ref.py" "$RW_TMP/files" "$RW_TMP/res/ref.json"
"$PY" "$ROOT/py/run_py.py" "$RW_TMP/files" "$RW_TMP/res"
NODE_PATH="$NODE_MODULES" node "$ROOT/js/run_js.js" "$RW_TMP/files" "$RW_TMP/res"
(cd "$ROOT/go" && go run main.go "$RW_TMP/files" "$RW_TMP/res")
(cd "$ROOT/rs" && cargo run --quiet -- "$RW_TMP/files" "$RW_TMP/res")

python3 "$ROOT/analyze.py" "$ROOT" "$RW_TMP/res"
