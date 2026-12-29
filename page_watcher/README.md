# Page watcher

A command that tells you when a value on a web page changes. You list pages with a schedule, a time zone
and a CSS selector. Each time you start it, it works out what is due, fetches those pages, keeps every
result in SQLite and prints what changed. It can write an encrypted backup, check it and restore it.

It does not install a background job: it runs when you, or a scheduler of your choice, start it.

```bash
cd page_watcher && ailang lock
cp pages.example.json pages.json      # then put your own pages in it
./run.sh plan                         # what is due, and the next runs; no requests
./run.sh run
```

It needs `sqlite3` and the AILANG release in [`.ailang-version`](.ailang-version) on `PATH`; this demo pins
its own. File names are relative to this folder.

```
CHANGED   price: 10.00 EUR -> 12.50 EUR
same      notice: Open today
FAILED    stock: HTTP status 500 (3 attempt(s))
3 of 5 page(s) were due, 1 failed
```

| Command | Does |
|---|---|
| `run` | Fetches what is due, records it, prints changes |
| `plan` | Shows what is due and the next three runs, in local time and UTC |
| `history PAGE` | Shows what was seen, newest first |
| `backup FILE`, `restore FILE NEW.db` | Write and restore an encrypted backup |
| `verify FILE` | Opens a backup in memory and compares it with the history |
| `check FILE PUBLIC-KEY` | Tests a backup without the secret key |
| `upload FILE --endpoint URL --bucket NAME` | Sends a backup to an S3-compatible store and reads it back |

`./run.sh --help` lists the options. The exit code is 0 when all is well, 1 when a page failed or a backup
differs, and 2 when the command could not run.

## The page list

`url` may be relative to `base`. Every host has to be in `hosts`, with its port unless that is 443. Plain
`http` works for this computer only. `timezone` defaults to UTC, `timeout` to `PT10S`. `attribute` reads an
attribute instead of the text. `redirect_hosts` lists other hosts from `hosts` that the page may redirect to.
Unknown settings are refused, so a typing mistake does not go unnoticed.

## Keys

```bash
openssl rand -base64 32 > my.key      # keep a copy somewhere else: without it a backup is lost
./run.sh backup today.backup --key-file my.key
```

`PAGE_WATCHER_KEY` works in place of `--key-file`. Uploads read `PAGE_WATCHER_S3_ACCESS_KEY` and
`PAGE_WATCHER_S3_SECRET_KEY`. Keys are never printed.

## Clock changes

- A time that is skipped when clocks go forward runs once, at the moment they jump.
- A time that happens twice when clocks go back runs the first time only.
- A schedule that names every hour, such as `*/15 * * * *`, follows real time through both.
- After several missed runs, the page is fetched once.
- If the computer's clock is set back, a recorded run is not repeated.

## How it is built

| Module | Does | Packages |
|---|---|---|
| `settings.ail` | reads and checks the page list | `uri`, `duration`, `css_select` |
| `schedule.ail` | decides what is due | `cron`, `timezone` |
| `crew.ail`, `job.ail` | start the fetching process and talk to it | `worker_rpc` |
| `fetcher.ail` | fetches pages; runs as that process | `http_helpers`, `retry`, `duration` |
| `extract.ail` | HTML to one line of safe text | `css_select` |
| `store.ail` | history | `sql_builder`, `sqlite_worker` |
| `vault.ail` | backups | `msgpack`, `secretbox`, `jwt_sign` |
| `upload.ail` | uploads | `s3_sigv4`, `http_helpers`, `timezone` |
| `watch_test.ail` | tests | `testing_utils` |

The watcher itself has no network access. It starts one fetching process per host, which has network access
to the hosts of those pages and nothing else: no files, no database, no keys. AILANG checks every redirect
against that list, so a page cannot send the watcher elsewhere. `worker_rpc` starts that process with a short
list of environment variables, so it never receives a key. Page text reaches SQL only as a `sql_builder`
value, and `sqlite_worker` passes it to `sqlite3` as quoted text over standard input, not on the command line.

Both packages start programs through `sh`, so AILANG's `--process-allowlist` has to allow `sh` and cannot limit
which programs the watcher itself starts.

A backup has two lines: a signed receipt and an AES-256-GCM box. The receipt shows when the backup was made and
how many checks it holds, to anyone who has the file.

## Tests

```bash
ailang test watch_test.ail            # 23 unit tests
./test.sh                             # 51 checks against web servers on 127.0.0.1
python3 checks/compare_schedule.py    # schedules against Python's zoneinfo
checks/s3_test.sh                     # uploads to a local moto server; needs uv
ailang verify schedule.ail            # proves that a recorded run is not picked again
```

Run on 29 December 2026 with AILANG v1.8.0, macOS, sqlite3 3.51.0, Python 3.14.5, moto 5.2.7, botocore 1.45.9:

- 2,758 of 2,758 schedules agree with a minute-by-minute search in Python, over 19 zones, most of them around clock changes.
- moto recomputes each upload's signature with botocore: the right key is accepted, a wrong one refused.
- `AILANG_COMPILE` off, `on` and `always` give identical output and databases. Fetching 40 pages took 3.2 to 3.6 s in each mode
  (medians of three, on a busy machine), so compiling makes no clear difference here: most of the time goes to starting `sqlite3`.
  The setting does not reach the fetching process.
- A backup of 4,000 checks (8 MB) was restored in under a second, with identical contents.

**Known limits**
- No test covers `https` pages or a redirect that is allowed. AILANG never follows a redirect to this computer, and the tests use no other.
- AILANG follows redirects itself and does not say where a page finally came from, so the history shows the address you listed.
- Pages are read as UTF-8, up to 5 MB, without running scripts. Values are cut at 2,000 characters, with a hash of the whole.
- A backup is made in memory and is not meant for millions of checks.

## Licence

[Apache-2.0](LICENSE). The demo holds no data from other people: the test pages are made up. The tools its results
were checked against are listed under `[attribution]` in [`ailang.toml`](ailang.toml).
