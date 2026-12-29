#!/bin/sh
# Run a command from this folder: ./run.sh plan, ./run.sh run, ./run.sh --help.
# Paths in the arguments are relative to this folder.
# Each program gets only what it needs. The watcher has no network access; it
# starts fetcher.ail, which has nothing but that. Programs are started through
# sh, so --process-allowlist cannot limit which ones. The upload has no database.
set -e
cd "$(dirname "$0")"
want=$(cat .ailang-version)
case "$(ailang --version | head -1)" in
  "AILANG $want") ;;
  *) echo "page-watcher: this demo needs AILANG $want on PATH, found: $(ailang --version | head -1)" >&2 ;;
esac
if [ "$1" = upload ]; then
  shift
  exec ailang run --caps IO,FS,Env,Net,Clock --net-allow-http --net-allow-localhost --entry main upload.ail -- "$@"
fi
exec ailang run --caps IO,FS,Env,Process,Stream,Clock,Rand --process-allowlist sh --entry main main.ail -- "$@"
