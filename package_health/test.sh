#!/usr/bin/env bash
# Runs the command on every fixture and compares output and exit code with
# fixtures/expected. The cases run side by side. No network, no writes here.
#   ./test.sh            compare
#   ./test.sh --accept   rewrite the expected files; read the git diff after
set -uo pipefail
cd "$(dirname "$0")"
out=$(mktemp -d)
trap 'rm -rf "$out"' EXIT

run() { # name, then the arguments
  local name=$1; shift
  ailang run --caps IO,FS,Env --entry main main.ail -- "$@" >"$out/$name.txt" 2>&1
  echo "exit $?" >>"$out/$name.txt"
}

run healthy check fixtures/healthy &
run loop check fixtures/loop &
run stale check fixtures/stale &
run stale-strict check fixtures/stale --strict --ignore 'early/*,old-floor/*' &
run broken check fixtures/broken &
run similar check fixtures/similar &
wait
run order order fixtures/healthy &
run order-loop order fixtures/loop &
run affected affected fixtures/healthy demo/base &
run diff diff fixtures/stale &
run bump diff fixtures/healthy --bump demo/base minor &
run mermaid graph fixtures/healthy &
run dot graph fixtures/loop --format dot &
run no-folder check fixtures/absent &
wait

if [[ "${1:-}" == --accept ]]; then
  mkdir -p fixtures/expected && cp "$out"/*.txt fixtures/expected/
  echo "wrote fixtures/expected"
  exit 0
fi
if diff -ru fixtures/expected "$out"; then echo "14 command cases: all as expected"; else exit 1; fi
