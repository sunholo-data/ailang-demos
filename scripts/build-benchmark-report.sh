#!/usr/bin/env bash
# Run the benchmark report demo with all its checks and copy the finished page.
# Needs duckdb and the CLI pinned in benchmark_report/.ailang-version on PATH.
# Run `cd benchmark_report && ailang lock` first.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEST=${1:?Usage: scripts/build-benchmark-report.sh OUTPUT_DIRECTORY}
mkdir -p "$DEST"
DEST=$(cd "$DEST" && pwd)
"$ROOT/benchmark_report/run.sh"
cd "$ROOT/benchmark_report/out/clean"
cp report.html "$DEST/index.html"
cp histogram.svg tokens.svg intervals.svg "$DEST/"
echo "Built the benchmark report page"
