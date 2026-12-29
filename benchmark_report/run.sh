#!/bin/sh
# Run the demo from its own folder. Arguments are passed on: ./run.sh report --seed 3
set -e
cd "$(dirname "$0")"
exec ailang run --caps IO,FS,Env,Process --process-allowlist duckdb --entry main main.ail "$@"
