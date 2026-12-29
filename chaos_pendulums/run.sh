#!/usr/bin/env bash
# ./run.sh serve [PORT]        build the page and serve it on this machine
# ./run.sh energy 10 100 7     the other commands are listed in main.ail
# Set AILANG to use an ailang command that is not on PATH.
set -euo pipefail
cd "$(dirname "$0")"
AILANG=${AILANG:-ailang}
if [ "${1:-}" = serve ]; then
  "$AILANG" lock >/dev/null
  ../scripts/build-chaos-pendulums.sh .site --speed
  echo "Open http://localhost:${2:-8080}/   Speed test: http://localhost:${2:-8080}/speed.html   Stop with Ctrl-C"
  exec python3 -m http.server "${2:-8080}" --bind 127.0.0.1 --directory .site
fi
exec "$AILANG" run --quiet --caps IO,Env --entry main main.ail -- "$@"
