#!/usr/bin/env bash
# End-to-end checks against two small web servers on 127.0.0.1 that this script
# starts and stops. The groups are independent and run side by side.
#   ./test.sh            everything
#   ./test.sh clocks     one group
# The keys are made for the run and thrown away. checks/s3_test.sh tests uploads.
set -uo pipefail
cd "$(dirname "$0")"
T=$(mktemp -d)
exec 9> >(exec python3 -I checks/server.py "$T")
trap 'exec 9>&-; rm -rf "$T"' EXIT
for _ in $(seq 100); do [ -f "$T/ports.json" ] && break; sleep 0.1; done
port() { python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$T/ports.json" "$1"; }
SHOP=$(port shop); OTHER=$(port other)

pass() { echo "ok   $group: $1"; }
fail() { echo "FAIL $group: $1"; [ -n "${2:-}" ] && sed 's/^/       /' <<<"${2:0:900}"; }
expect() { # name, exit code, text, command...
  local name=$1 code=$2 text=$3 rc; shift 3
  out=$("$@" 2>&1); rc=$?
  if [ $rc = "$code" ] && [[ $out == *"$text"* ]]; then pass "$name"; else fail "$name (exit $rc, wanted $code and '$text')" "$out"; fi
}
same() { if [ "$2" = "$3" ]; then pass "$1"; else fail "$1" "wanted: $2
got:    $3"; fi; }
pages() { # file, schedule, zone, page names...: one entry per name, selector .price
  python3 - "$SHOP" "$@" <<'E'
import json, sys
port, file, schedule, zone, *names = sys.argv[1:]
json.dump({"base": "http://127.0.0.1:%s/" % port, "hosts": ["127.0.0.1:%s" % port], "pages": [
    {"name": n, "url": "/" + n, "schedule": schedule, "timezone": zone, "selector": ".price", "timeout": "PT0.6S"} for n in names]}, open(file, "w"))
E
}
sql() { sqlite3 "$D/w.db" "$1"; }
watch() { ./run.sh "$1" --pages "$D/pages.json" --db "$D/w.db" "${@:2}"; }

changes() {
  pages "$D/pages.json" "*/10 * * * *" UTC price
  expect "first value" 0 "first     price: 10.00 EUR" watch run --now 2026-05-01T10:01:00Z
  expect "not due again in the same slot" 0 "0 of 1 page(s) were due" watch run --now 2026-05-01T10:09:59Z
  expect "same value" 0 "same      price: 10.00 EUR" watch run --now 2026-05-01T10:10:00Z
  curl -s -X POST "http://127.0.0.1:$SHOP/set?price=12.50"
  expect "changed value" 0 "CHANGED   price: 10.00 EUR -> 12.50 EUR" watch run --now 2026-05-01T10:20:00Z
  expect "history, newest first" 0 "2026-05-01 10:20 UTC  12.50 EUR
2026-05-01 10:10 UTC  10.00 EUR" watch history price
  expect "no history for an unknown page" 2 "no history" watch history nothing
}

failures() {
  pages "$D/pages.json" "@hourly" UTC flaky busy nothere empty
  expect "one failure gives exit code 1" 1 "3 failed" watch run
  [[ $out == *"first     flaky: steady"* ]] && pass "two 503 answers, then a value" || fail "two 503 answers, then a value" "$out"
  [[ $out == *"busy: HTTP status 429, and it asks to wait 1d (1 attempt(s))"* ]] && pass "a long Retry-After is not waited for" || fail "a long Retry-After" "$out"
  [[ $out == *"nothere: HTTP status 404 (1 attempt(s))"* ]] && pass "404 is not tried again" || fail "404 is not tried again" "$out"
  [[ $out == *"empty: '.price' is empty"* ]] && pass "an empty value is a failure" || fail "an empty value is a failure" "$out"
  pages "$D/pages.json" "@hourly" UTC down slow long
  D2=$D/w2.db; out=$(./run.sh run --pages "$D/pages.json" --db "$D2" 2>&1)
  [[ $out == *"down: HTTP status 500 (3 attempt(s))"* && $out == *"slow: Network error"*"(3 attempt(s))"* ]] && pass "500 and timeouts are tried three times" || fail "500 and timeouts" "$out"
  [[ $out == *"long: left alone: the host failed six times in a row (0 attempt(s))"* ]] && pass "a host that keeps failing is left alone" || fail "a host that keeps failing" "$out"
}

reach() {
  local names=(escape escape-short escape-name escape-user escape-backslash escape-file escape-metadata two-steps loop moved)
  pages "$D/pages.json" "@hourly" UTC "${names[@]}"
  expect "every redirect is refused" 1 "10 failed" watch run
  same "and none was tried twice" "10" "$(sql "select count(*) from checks where attempts = 1 and value is null")"
  same "no request reached another host or name" "" "$(grep -E 'escaped|other .*price' "$T/hits.log")"
  pages "$D/pages.json" "@hourly" UTC price
  sed -i.bak "s|\"url\": \"/price\"|\"url\": \"//127.0.0.1:$OTHER/price\"|" "$D/pages.json"
  expect "an address on another host is refused before any request" 2 "is not in 'hosts'" watch run
}

hostile() {
  pages "$D/pages.json" "@hourly" UTC hostile bytes long huge deep binary
  expect "hostile pages" 1 "3 failed" watch run
  same "no control characters are printed" "" "$(printf %s "$out" | LC_ALL=C grep -n "$(printf '[\001-\010\013-\037\177]')")"
  same "the SQL in a page is stored as text" "x'); DROP TABLE checks; -- \"q\" ? ?1 :a \$b \\' %s \${x} [31mred [0m" "$(sql "select substr(value, 1, instr(value, '[0m') + 2) from checks where page = 'hostile'")"
  same "the table holds what it should" "6|3" "$(sql "select count(*), count(value) from checks")"
  same "a long value is cut and hashed" "1" "$(sql "select count(*) from checks where page = 'long' and length(value) <= 2000 and value like '%sha256:%'")"
  python3 - "$D/pages.json" <<'E'
import json, sys
d = json.load(open(sys.argv[1]))
d["pages"] = [dict(d["pages"][0], url="/long", name="n'); DELETE FROM checks; --")]
json.dump(d, open(sys.argv[1], "w"))
E
  expect "a hostile page name" 0 "first" watch run
  expect "is found again by that name" 0 "sha256" watch history "n'); DELETE FROM checks; --"
  same "and deleted nothing" "7" "$(sql "select count(*) from checks")"
}

backups() {
  openssl rand -base64 32 >"$D/key"; openssl rand -base64 32 >"$D/key2"
  pages "$D/pages.json" "*/10 * * * *" UTC long hostile nothere
  for m in 00 10 20; do watch run --now "2026-05-01T10:$m:00Z" >"$D/log" 2>&1; done
  local k=(--key-file "$D/key")
  expect "backup" 0 "9 check(s), encrypted" watch backup "$D/b" "${k[@]}"
  expect "an existing file is not overwritten" 2 "nothing was written" watch backup "$D/b" "${k[@]}"
  expect "verify" 0 "every check in it is in" watch verify "$D/b" "${k[@]}"
  expect "restore" 0 "read back" watch restore "$D/b" "$D/new.db" "${k[@]}"
  same "the restored database is identical" "$(sqlite3 "$D/w.db" .dump | shasum)" "$(sqlite3 "$D/new.db" .dump | shasum)"
  expect "restore does not replace a database" 2 "nothing was written" watch restore "$D/b" "$D/w.db" "${k[@]}"
  expect "the key from the environment" 0 "opened and complete" env PAGE_WATCHER_KEY="$(cat "$D/key")" ./run.sh verify "$D/b" --db "$D/w.db"
  local public; public=$(./run.sh public-key "${k[@]}" 2>/dev/null)
  expect "the receipt, with the public key only" 0 "9 check(s)" ./run.sh check "$D/b" "$public"
  expect "another key" 2 "receipt is not valid" watch verify "$D/b" --key-file "$D/key2"
  same "page text is not readable in the backup" "0" "$(grep -c -e DROP -e hostile "$D/b")"
  python3 - "$D/b" <<'E'
import sys
one, two = open(sys.argv[1]).read().splitlines()
flip = lambda s, i: s[:i] + ("A" if s[i] != "A" else "B") + s[i + 1:]
for name, text in {"box": (one, flip(two, len(two) // 2)), "receipt": (flip(one, len(one) // 2), two), "short": (one, two[:-9]), "empty": ("", "")}.items():
    open(sys.argv[1] + "." + name, "w").write("\n".join(text) + "\n")
E
  watch run --now 2026-05-01T10:30:00Z >"$D/log" 2>&1; watch backup "$D/later" "${k[@]}" >"$D/log" 2>&1
  { head -1 "$D/later"; tail -1 "$D/b"; } >"$D/b.mixed"
  for bad in box receipt short empty mixed; do
    expect "tampered backup ($bad) is refused" 2 "page-watcher: " watch restore "$D/b.$bad" "$D/bad.db" "${k[@]}"
  done
  same "and nothing is left behind" "" "$(ls "$D" | grep bad.db)"
  sqlite3 "$D/new.db" "update checks set value = 'other' where id = 1"
  expect "a history that was changed later is noticed" 1 "1 check(s)" ./run.sh verify "$D/b" --db "$D/new.db" "${k[@]}"
  expect "a bad key is not repeated" 2 "the key" env PAGE_WATCHER_KEY=dummy-not-a-key ./run.sh verify "$D/b" --db "$D/w.db"
  [[ $out != *dummy-not* ]] && pass "in the message" || fail "the message repeats the key" "$out"
}

clocks() {
  pages "$D/pages.json" "30 2 * * *" Europe/Copenhagen price
  local due=() t
  # Every half hour through both nights on which the clocks change.
  for t in 2026-03-28T23:30 2026-03-29T00:30 2026-03-29T01:00 2026-03-29T01:30 2026-03-29T02:30 2026-10-24T23:30 2026-10-25T00:30 2026-10-25T01:00 2026-10-25T01:30 2026-10-25T02:30; do
    watch run --now "$t:00Z" 2>&1 | grep -q "^1 of 1" && due+=("$t")
  done
  same "one run in each night" "2026-03-28T23:30 2026-03-29T01:00 2026-10-24T23:30 2026-10-25T00:30" "${due[*]}"
  pages "$D/pages.json" "0 * * * *" UTC price
  watch run --now 2027-01-01T12:00:00Z >"$D/log" 2>&1
  expect "computer clock set back: nothing is repeated" 0 "0 of 1" watch run --now 2026-10-25T00:31:00Z
  expect "and the next hour is not skipped" 0 "1 of 1" watch run --now 2026-10-25T03:00:00Z
}

together() {
  pages "$D/pages.json" "@hourly" UTC price
  watch run --now 2026-05-01T10:00:00Z >"$D/log" 2>&1
  for i in 1 2 3 4; do watch run --now 2026-05-01T11:00:00Z >"$D/log$i" 2>&1 & done; wait
  same "four watchers at once record a run once" "1" "$(sql "select count(*) from checks where slot = 1777633200000")"
}

child() {
  pages "$D/pages.json" "@hourly" UTC price
  local real; real=$(command -v ailang); mkdir "$D/bin"
  start() { PATH="$D/bin:$PATH" "$real" run --caps IO,FS,Env,Process,Stream,Clock,Rand --process-allowlist sh --entry main main.ail -- run --pages "$D/pages.json" --db "$D/$1.db"; }
  printf '#!/bin/sh\nexit 3\n' >"$D/bin/ailang"; chmod +x "$D/bin/ailang"
  expect "the fetching process dies" 1 "FAILED    price: the fetching process ended without an answer" start dies
  printf '#!/bin/sh\necho rubbish\necho %s\n' "'{\"jsonrpc\":\"2.0\",\"id\":99,\"result\":{\"value\":\"x\",\"attempts\":1}}'" >"$D/bin/ailang"
  expect "the fetching process talks rubbish" 1 "ignored an answer for an unknown request" start rubbish
  printf '#!/bin/sh\nenv >%s\n' "'$D/env'" >"$D/bin/ailang"
  export PAGE_WATCHER_KEY=dummy-not-a-key; start env >/dev/null 2>&1; unset PAGE_WATCHER_KEY
  same "the fetching process gets PATH but no key" "1 0" "$(grep -c '^PATH=' "$D/env") $(grep -c dummy-not-a-key "$D/env")"
}

run_group() { group=$1; D=$T/$1; mkdir "$D"; "$1"; }
if [ $# = 0 ]; then set -- changes failures reach hostile backups clocks together child; fi
for g in "$@"; do run_group "$g" >"$T/$g.out" 2>&1 & jobs_running+=($!); done
for p in "${jobs_running[@]}"; do wait "$p"; done
for g in "$@"; do cat "$T/$g.out"; done
ok=$(cat "$T"/*.out | grep -c '^ok'); bad=$(cat "$T"/*.out | grep -c '^FAIL')
echo "$ok passed, $bad failed"
[ "$bad" = 0 ] && [ "$ok" -gt 0 ]
