#!/usr/bin/env bash
# Run the prediction workbook with its Python comparison and copy the finished page.
# Needs uv and the CLI pinned in prediction_workbook/.ailang-version on PATH.
# Run `cd prediction_workbook && ailang lock` first.
set -euo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
DEST=${1:?Usage: scripts/build-prediction-workbook.sh OUTPUT_DIRECTORY}
mkdir -p "$DEST"
DEST=$(cd "$DEST" && pwd)
AILANG_COMPILE=on "$ROOT/prediction_workbook/run.sh"
cd "$ROOT/prediction_workbook/out"
cp report.html "$DEST/index.html"
cp groups.svg mass.svg survival.svg "$DEST/"
echo "Built the prediction workbook page"
