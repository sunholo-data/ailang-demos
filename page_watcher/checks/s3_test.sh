#!/usr/bin/env bash
# Uploads to a local S3 test server that checks signatures. Needs uv, which puts
# moto in a throwaway environment.
set -uo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d)
exec 9> >(exec uv run --no-project --with 'moto[server]==5.*' python checks/s3_server.py "$T" 2>"$T/log")
trap 'exec 9>&-; rm -rf "$T"' EXIT
for _ in $(seq 150); do
  [ -f "$T/s3.json" ] && break
  grep -q Traceback "$T/log" && break
  sleep 0.2
done
[ -f "$T/s3.json" ] || { echo "the S3 test server did not start:"; tail -3 "$T/log"; exit 1; }
field() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$T/s3.json" "$1"; }
bad=0
expect() { # name, wanted exit code, wanted text, command...
  local name=$1 code=$2 text=$3 out rc; shift 3
  out=$("$@" 2>&1); rc=$?
  if [ $rc = "$code" ] && [[ $out == *"$text"* ]]; then echo "ok   $name"; else echo "FAIL $name (exit $rc): ${out:0:300}"; bad=1; fi
}
printf 'line one\nsbx1.é "quoted"\n' >"$T/file"
to=(--endpoint "$(field endpoint)" --bucket page-watcher-test)
export PAGE_WATCHER_S3_ACCESS_KEY PAGE_WATCHER_S3_SECRET_KEY
PAGE_WATCHER_S3_ACCESS_KEY=$(field id); PAGE_WATCHER_S3_SECRET_KEY=$(field secret)
echo "$(field versions)"
expect "upload and read back" 0 "unchanged" ./run.sh upload "$T/file" "${to[@]}"
expect "a name with a space, a slash and an accent" 0 "unchanged" ./run.sh upload "$T/file" "${to[@]}" --object "2026/dé c+1.backup"
expect "no such bucket" 2 "status 404" ./run.sh upload "$T/file" --endpoint "$(field endpoint)" --bucket other-bucket
PAGE_WATCHER_S3_SECRET_KEY=dummy-wrong-key expect "a wrong secret is refused" 2 "SignatureDoesNotMatch" ./run.sh upload "$T/file" "${to[@]}"
expect "plain http to another computer is refused" 2 "needs https" ./run.sh upload "$T/file" --endpoint http://192.0.2.1:9000 --bucket page-watcher-test
exit $bad
