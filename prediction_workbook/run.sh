#!/bin/sh
# The whole workbook: AILANG, then Python, then the report. Options are passed on: ./run.sh --seed 7
# ./run.sh alone  leaves Python out.
set -e
cd "$(dirname "$0")"
work() { ailang run --caps IO,FS,Env --entry main main.ail -- "$@"; }
if [ "$1" = alone ]; then work "$@"; exit; fi
out=out; prev=
for a in "$@"; do case "$prev" in --out|-o) out=$a ;; esac; case "$a" in --out=*) out=${a#--out=} ;; esac; prev=$a; done
work plan "$@"
uv run --quiet --no-project checks/python_side.py "$out"
work report "$@"
