#!/usr/bin/env bash
# Run the LinkedIn pure-function tests. Exit non-zero on any FAIL.
#
# Why a bash wrapper around ailang run? AILANG's inline `tests [...]` syntax
# has a known harness bug on functions that call imported stdlib, so we use a
# main() that prints PASS/FAIL lines and grep them here.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_ROOT"

# Run one test module; keep only PASS/FAIL/sectioning lines.
run_tests() {
  local file="$1" caps="$2" lines
  lines="$(ailang run --entry main --caps "$caps" "$file" 2>&1 \
    | grep -E '^(PASS:|FAIL:|── )' || true)"
  if [ -z "$lines" ]; then
    echo "FAIL: $file produced no output — re-run: ailang run --entry main --caps $caps $file"
  fi
  echo "$lines"
}

# test_extract_sample.ail also reads every published page, so the
# scheduled job runs it before it commits. Pass --pages to run only that.
if [ "${1:-}" = "--pages" ]; then
  output="$(run_tests linkedin/tests/test_extract_sample.ail IO,FS)"
else
  output="$(run_tests linkedin/tests/test_pure.ail IO
            run_tests linkedin/tests/test_extract_sample.ail IO,FS)"
fi

echo "$output"

pass="$(echo "$output" | grep -c '^PASS:' || true)"
fail="$(echo "$output" | grep -c '^FAIL:' || true)"
echo ""
echo "Summary: ${pass} passed, ${fail} failed"

if [ "$fail" -gt 0 ] || [ "$pass" -eq 0 ]; then
  exit 1
fi
