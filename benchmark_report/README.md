# From a messy file to a finished report

A command-line program that turns AILANG's public benchmark results into a report with tables, statistics and charts. It shows 20 AILANG packages working together.

[See the report it makes](example/report.md).

## Run it

You need the AILANG release in [`.ailang-version`](.ailang-version) and the `duckdb` command.

```bash
cd benchmark_report
ailang lock
./run.sh
```

This writes `out/clean/report.html` and `out/clean/report.md`. It stops with an error if any check fails.

`./run.sh report` skips DuckDB. `--seed 3` makes a different mess. `AILANG_COMPILE=on ./run.sh` gives the same output faster.

## What it does

1. Reads the benchmark JSON, checks every field, and writes two CSV files: results and tasks.
2. Makes a second copy that is **messy on purpose**.
3. Cleans, joins and analyses each copy with the same code.
4. Stops unless both copies give exactly the same report, numbers and charts.
5. Recomputes the group totals in DuckDB, in separate SQL, and stops unless they match.

The mess is made from a seed, so it can be repeated. It adds stray spaces, mixed case, odd column names, `NA` and blank values, blank rows, duplicates spelled differently, and line breaks inside quoted text. Nothing is lost for good: a blank task id is the one above it, and a missing pass count follows from the pass rate. If two rows disagree, or a number cannot be worked out, cleaning stops with an error.

## Where each package is used

| Package | Used for |
|---|---|
| `decode` | Checking the JSON and naming the field that is wrong |
| `csv` | Reading and writing the files |
| `csv_stream` | Counting the rows of `results.csv` a second way. It cannot read line breaks inside quotes, so it is not used on `tasks.csv` |
| `prng` | The seeded mess |
| `table_core` | Typed tables |
| `table_clean` | Column names, blank rows, duplicates |
| `table_reshape` | Filling task ids down, wide and long forms |
| `table_verbs` | Sorting, joining, grouping |
| `stats_desc` | Means, quartiles, rank correlation |
| `hypothesis` | Wilcoxon test, bootstrap intervals, Benjamini-Hochberg |
| `plot_spec`, `svg_plot` | Histogram and scatter plot |
| `scales`, `color` | The interval chart, which `svg_plot` cannot draw |
| `format_num`, `table_fmt` | Numbers and tables |
| `template`, `markdown` | The report text and the web page |
| `duckdb` | The independent totals |
| `testing_utils` | Text comparisons in the tests |

## Data

[`data/extract.json`](data/extract.json) (180 KB) is cut from `docs/static/benchmarks/latest.json` in [sunholo-data/ailang](https://github.com/sunholo-data/ailang), commit `6a0f1dbec697956422e9a67eafb7c639e4a404ac`, Apache-2.0 ([licence](https://github.com/sunholo-data/ailang/blob/6a0f1dbec697956422e9a67eafb7c639e4a404ac/LICENSE)). Changes: only the fields used here, AILANG and Python only, and the first 160 characters of each task prompt. To make it again:

```bash
C=6a0f1dbec697956422e9a67eafb7c639e4a404ac
curl -fLo /tmp/latest.json https://raw.githubusercontent.com/sunholo-data/ailang/$C/docs/static/benchmarks/latest.json
./run.sh extract /tmp/latest.json --commit $C
```

The command checks that the extract and the full file give the same tables.

The file's own `languageStats.successRate` is not used: for two tasks it disagrees with the run counts in the same file.

## Checks

```bash
ailang test --package .
uv run --no-project checks/compare.py   # after ./run.sh
```

Results on 28 December 2026 with AILANG v1.7.0:

- 36 tests pass. One cleans 200 different messes of a small sample.
- 186 values agree with pandas 2.3.3 and scipy 1.16.3 (Python 3.13.7) to within 1e-9. Bootstrap intervals use different random numbers, so they are only reported; the largest gap was 0.017, or 1.7 percentage points.
- DuckDB agrees on 12 tier groups and 18 model setups.
- Two runs give identical files.
- Median of four runs of `./run.sh report`: 3.64 s normally, 0.96 s with `AILANG_COMPILE=on`, with identical output. Other work was running on the machine.
