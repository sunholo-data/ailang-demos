# Changelog

## 0.2.2

- The report says that AILANG packages do the analysis, and names the ones behind each step and chart.

## 0.2.1

- The report is on the demos website, and the page links to its source.
- GitHub Actions runs the tests and checks on pull requests and before each deployment.

## 0.2.0

- Needs AILANG v1.8.0 and uses the newest package versions.
- `csv_stream` now also counts the rows of `tasks.csv`, whose quoted text contains line breaks.
- A failing text comparison in the tests shows its message (`testing_utils` `passed`).
- The data comes from the corrected benchmark file. The report's numbers and charts are unchanged.
- Licensed under Apache-2.0, with its sources listed.

## 0.1.0

- First version: benchmark JSON to CSV, a seeded messy copy, cleaning, statistics, charts, Markdown and HTML, checked with DuckDB.
