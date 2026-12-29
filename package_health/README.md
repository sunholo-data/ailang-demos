# Package health

A command that checks a folder of AILANG packages. It reads every `ailang.toml` below the folder and
reports what is wrong, what is out of date, and what a change would reach. It only reads: no file is
written and no network call is made. Its effects are `IO`, `FS` (reading) and `Env`.

```bash
cd package_health && ailang lock
ailang run --caps IO,FS,Env --entry main main.ail -- check ../../ailang-packages/packages
```

The `--` keeps the command's own flags away from `ailang run`. It needs the AILANG release in
[`.ailang-version`](.ailang-version); this demo pins its own.

## Commands

| Command | Prints |
|---|---|
| `check FOLDER` | Problems, the packages with the widest reach, and a summary |
| `order FOLDER` | A valid build order, dependencies first |
| `affected FOLDER PACKAGE` | Every package a change to PACKAGE reaches, and in how many steps |
| `diff FOLDER` | A patch that brings stale dependencies up to date |
| `diff FOLDER --bump PACKAGE major\|minor\|patch` | A patch for a new version and everything that pins it |
| `graph FOLDER [--format mermaid\|dot]` | The dependency graph |

The exit code is 0 when healthy, 1 when there are errors (with `--strict`, warnings too), and 2 when the
command could not run. A piped report has no colours and one line per finding.

| Finding | Level | Meaning |
|---|---|---|
| `unparsable`, `unreadable` | error | Not TOML, a table defined twice, or not readable |
| `missing-field`, `empty-field`, `wrong-type` | error | `name`, `version` or `edition`; a warning for `ailang` and `description` |
| `bad-name`, `bad-version`, `bad-dependency` | error | Not `vendor/name`, not a semantic version, or a version range |
| `bad-path` | error | A path dependency with no manifest there, or another package's |
| `duplicate-name`, `loop` | error | Two manifests with one name; packages that need each other |
| `stale`, `ahead` | warning | A pinned version older or newer than the newest in the folder |
| `similar-name` | warning | Names that differ by an underscore or one edit, or are alike beyond `--similarity` |
| `toolchain` | warning | Promises an older `ailang` than one of its dependencies needs |
| `outside` | note | A dependency that is not in the folder, so it was not checked |

`--ignore`, `--similarity` and `--strict` can also be set in the environment (`PACKAGE_HEALTH_IGNORE`
and so on) or in a file given with `--settings`. A flag beats the environment, which beats the file. The
file is never picked up by itself, so a folder cannot switch off its own checks.

## How it is built

`main.ail` is the only module with file access. The rest is pure.

| Module | Packages it uses |
|---|---|
| `manifest.ail`: one manifest | `toml`, `semver`, `path` |
| `links.ail`: loops, order, reach | `graph_core`, `graph_algo`, `deque`, `pqueue` |
| `checks.ail`: checks across the folder | `semver`, `text_metrics`, `iter_ext`, `path` |
| `preview.ail`: patches | `diff`, `semver` |
| `settings.ail`: options | `config`, `dotenv` |
| `report.ail`, `main.ail`: output | `terminal_ui`, `path` |
| `health_test.ail` | `testing_utils` |

`deque` is here because `graph_algo.bfs` does not give distances. `pqueue` picks the eight widest
packages; at this size a sort would do as well.

## Tests

```bash
ailang test --package . --allow-skips   # unit tests
./test.sh                               # 14 command runs against fixtures/expected
uv run --no-project --python 3.13 --with packaging==26.4 --with semver==3.2.2 --with networkx==3.7 \
    python compare.py ../../ailang-packages/packages
```

`--allow-skips` is needed because AILANG cannot generate inputs for the derived property tests of
eight functions. The functions have ordinary tests.

`compare.py` checks the packages against Python. Run on 29 December 2026 with AILANG v1.8.0, Python
3.13.7, packaging 26.4, semver 3.2.2 and networkx 3.7:

| Compared | Agreement |
|---|---|
| Parsed manifests, `tomllib` | 192 of 192 real ones (147 from `ailang-packages` main, 45 from an older checkout) |
| Version order, `semver` | 4,000 of 4,000 random pairs |
| Version order without prereleases, `packaging` | 177 of 177 pairs |
| Build order, loops, affected packages, `networkx` | 400 of 400 random graphs, 130 with loops |

`packaging` follows Python's own version rules, which order prereleases differently, so only plain
releases are compared with it.

The patches from `diff` were applied to copies of `fixtures/stale` with `patch` and `git apply`: with LF
and CRLF line ends, and without a final newline.

**Known limits.** `diff` edits versions written in double quotes on the dependency's own line and refuses
other forms.
