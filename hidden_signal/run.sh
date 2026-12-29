#!/usr/bin/env bash
# ./run.sh run | find FILE | coverage | solver     (paths are relative to this folder)
cd "$(dirname "$0")" && exec ailang run --caps IO,FS,Env --entry main main.ail -- "$@"
