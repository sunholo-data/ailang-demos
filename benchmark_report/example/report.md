# AILANG and Python on the same benchmark tasks

AILANG benchmark release v1.0.2, published 2026-12-17.

**AILANG packages did all the analysis on this page.** An AILANG program read the data, cleaned it, ran the statistics, drew the charts and wrote the page. This is a demo of those packages, not a new benchmark result.

Source: [`docs/static/benchmarks/latest.json`](https://github.com/sunholo-data/ailang/blob/0eef8b90efdb11a57ea5845a93ca11d5f5349d1c/docs/static/benchmarks/latest.json) at commit `0eef8b90efdb`.

## The packages behind it

- **Read and check the data:** [decode](https://ailang.sunholo.com/docs/packages/sunholo/decode), [csv](https://ailang.sunholo.com/docs/packages/sunholo/csv) and [csv_stream](https://ailang.sunholo.com/docs/packages/sunholo/csv_stream)
- **Make a messy copy to test the cleaning:** [prng](https://ailang.sunholo.com/docs/packages/sunholo/prng)
- **Clean, join and group:** [table_core](https://ailang.sunholo.com/docs/packages/sunholo/table_core), [table_clean](https://ailang.sunholo.com/docs/packages/sunholo/table_clean), [table_reshape](https://ailang.sunholo.com/docs/packages/sunholo/table_reshape) and [table_verbs](https://ailang.sunholo.com/docs/packages/sunholo/table_verbs)
- **Statistics:** [stats_desc](https://ailang.sunholo.com/docs/packages/sunholo/stats_desc) and [hypothesis](https://ailang.sunholo.com/docs/packages/sunholo/hypothesis)
- **Charts:** [plot_spec](https://ailang.sunholo.com/docs/packages/sunholo/plot_spec), [svg_plot](https://ailang.sunholo.com/docs/packages/sunholo/svg_plot), [scales](https://ailang.sunholo.com/docs/packages/sunholo/scales) and [color](https://ailang.sunholo.com/docs/packages/sunholo/color)
- **Tables, text and web page:** [format_num](https://ailang.sunholo.com/docs/packages/sunholo/format_num), [table_fmt](https://ailang.sunholo.com/docs/packages/sunholo/table_fmt), [template](https://ailang.sunholo.com/docs/packages/sunholo/template) and [markdown](https://ailang.sunholo.com/docs/packages/sunholo/markdown)
- **Check the totals and test the program:** [duckdb](https://ailang.sunholo.com/docs/packages/sunholo/duckdb) and [testing_utils](https://ailang.sunholo.com/docs/packages/sunholo/testing_utils)

No Python was used to make this page. Python appears here only as the language AILANG is compared with, and in pandas and SciPy, which check the finished numbers.

## What was compared

The file holds 4,579 AILANG and Python runs of 98 tasks by 45 model setups. A model setup is a model plus the way it was run. Most setups did not run every task in both languages, so a plain average would compare different tasks. Everything about pass rates below uses only the 954 cases where the same setup ran the same task in both languages. They cover 79 tasks and 24 setups.

| Language | Setup and task pairs |  Runs | Passes | Pass rate |
| -------- | -------------------: | ----: | -----: | --------: |
| AILANG   |                  954 | 1,743 |  1,537 |     88.2% |
| Python   |                  954 | 1,447 |  1,305 |     90.2% |

## Overall

There is no clear overall difference. Averaged over tasks, AILANG's pass rate differs from Python's by -1.5 points, and the 95% interval runs from -4.2 to +1.0 (Wilcoxon signed-rank p = 0.133, 79 tasks, 64 of them with any difference). That does not show the two are equal; this data cannot tell.

![Histogram of the pass rate difference per task](histogram.svg)

*Test and interval computed with [hypothesis](https://ailang.sunholo.com/docs/packages/sunholo/hypothesis). Chart drawn with [plot_spec](https://ailang.sunholo.com/docs/packages/sunholo/plot_spec) and [svg_plot](https://ailang.sunholo.com/docs/packages/sunholo/svg_plot).*

## By tier

Counts of runs, for description only. Tiers contain different tasks and were run by different setups, so do not compare one tier with another.

| Tier and language     | Pairs | Runs | Passes | Pass rate |
| --------------------- | ----: | ---: | -----: | --------: |
| core, AILANG          |   381 |  729 |    668 |     91.6% |
| core, Python          |   381 |  527 |    499 |     94.7% |
| frontier, AILANG      |    46 |   75 |     49 |     65.3% |
| frontier, Python      |    46 |   56 |     38 |     67.9% |
| long-frontier, AILANG |    16 |   21 |     17 |     81.0% |
| long-frontier, Python |    16 |   18 |     14 |     77.8% |
| smoke, AILANG         |   109 |  308 |    268 |     87.0% |
| smoke, Python         |   109 |  307 |    272 |     88.6% |
| stretch, AILANG       |   341 |  517 |    457 |     88.4% |
| stretch, Python       |   341 |  452 |    413 |     91.4% |
| vision, AILANG        |    61 |   93 |     78 |     83.9% |
| vision, Python        |    61 |   87 |     69 |     79.3% |

*Joined and grouped with [table_verbs](https://ailang.sunholo.com/docs/packages/sunholo/table_verbs), and checked with [duckdb](https://ailang.sunholo.com/docs/packages/sunholo/duckdb).*

## By model setup

Setups with at least 20 shared tasks, in alphabetical order. 6 setups had fewer and are left out. "Differ" is the number of tasks where the two pass rates differ. The p-value is adjusted for testing 18 setups at once (Benjamini-Hochberg).

| Setup                              | Tasks | Differ | Runs (AILANG / Python) | AILANG | Python | Difference |   95% interval | Adjusted p |
| ---------------------------------- | ----: | -----: | ---------------------: | -----: | -----: | ---------: | -------------: | ---------: |
| agy-gemini-4-hydrogen              |    55 |      1 |                55 / 55 | 100.0% |  98.2% |       +1.8 |    0.0 to +5.5 |      1.000 |
| claude-haiku-5-5                   |    64 |     10 |              144 / 119 |  93.8% |  91.4% |       +2.3 |   -4.2 to +8.6 |      0.688 |
| claude-sonnet-5-5                  |    60 |     10 |               107 / 60 |  94.4% |  91.7% |       +2.8 |  -5.8 to +12.0 |      0.688 |
| gemini-3-5-flash-lite              |    60 |     24 |                60 / 60 |  58.3% |  68.3% |      -10.0 |  -25.0 to +5.0 |      0.622 |
| gemini-3-8-flash                   |    60 |      5 |               113 / 60 |  96.7% |  93.3% |       +3.3 |  -1.7 to +10.0 |      0.622 |
| gemini-4-hydrogen                  |    60 |      4 |                60 / 60 | 100.0% |  93.3% |       +6.7 |  +1.7 to +13.3 |      0.323 |
| gpt6-1-terra                       |    60 |      2 |                60 / 60 |  96.7% |  93.3% |       +3.3 |    0.0 to +8.3 |      0.622 |
| gpt6-luna                          |    64 |     10 |              147 / 134 |  92.7% |  94.3% |       -1.6 |   -7.3 to +4.4 |      0.735 |
| motoko-local-qwen3-6-35b-a3b-mxfp8 |    38 |      1 |                85 / 88 | 100.0% |  99.1% |       +0.9 |    0.0 to +2.6 |      1.000 |
| motoko-local-qwen3-8-27b           |    35 |      2 |                60 / 57 |  98.1% | 100.0% |       -1.9 |    -4.8 to 0.0 |      0.622 |
| opencode-qwen3-5-35b-a3b-mxfp8     |    38 |     20 |              110 / 114 |  69.3% |  94.7% |      -25.4 | -38.6 to -13.2 |      0.017 |
| opencode-qwen3-6-35b-a3b-mxfp8     |    38 |     26 |                86 / 86 |  43.0% |  53.5% |      -10.5 |  -28.9 to +7.9 |      0.622 |
| opencode-qwen3-8-27b               |    38 |      2 |               102 / 62 |  99.1% |  99.1% |        0.0 |   -2.6 to +2.6 |      1.000 |
| or-deepseek-v4-1-flash             |    60 |      7 |               101 / 60 |  86.7% |  90.0% |       -3.3 |  -10.8 to +4.2 |      0.735 |
| or-glm-5-3-flash                   |    60 |     19 |                85 / 60 |  80.8% |  71.7% |       +9.2 |  -3.3 to +21.7 |      0.479 |
| pi-qwen3-5-35b-a3b-mxfp8           |    38 |     17 |              114 / 114 |  82.5% |  98.2% |      -15.8 |  -25.4 to -7.0 |      0.018 |
| pi-qwen3-6-35b-a3b-mxfp8           |    38 |      8 |                85 / 84 |  84.2% |  95.6% |      -11.4 |  -21.1 to -2.6 |      0.195 |
| pi-qwen3-8-27b                     |    38 |      2 |               101 / 62 |  99.1% |  99.1% |        0.0 |   -2.6 to +2.6 |      1.000 |

![Pass rate difference by model setup with 95% intervals](intervals.svg)

*Tests, intervals and adjusted p-values computed with [hypothesis](https://ailang.sunholo.com/docs/packages/sunholo/hypothesis). Chart drawn with [scales](https://ailang.sunholo.com/docs/packages/sunholo/scales) and [color](https://ailang.sunholo.com/docs/packages/sunholo/color).*

After adjustment, 2 of 18 setups show a difference: opencode-qwen3-5-35b-a3b-mxfp8 (-25.4 points), pi-qwen3-5-35b-a3b-mxfp8 (-15.8 points). Where few tasks differ, the p-value says little either way.

This table does not rank models. The setups ran different sets of tasks.

## Output length

Average output tokens per task, for the 79 tasks with runs in both languages. These averages come straight from the file and cover all runs of a task, so the mix of models behind the two columns differs. Treat them as a description, not a comparison.

| Language | Tasks | Minimum | Lower quartile | Median | Upper quartile | Maximum |  Mean |
| -------- | ----: | ------: | -------------: | -----: | -------------: | ------: | ----: |
| AILANG   |    79 |     134 |          1,089 |  2,205 |          7,261 |  23,541 | 5,159 |
| Python   |    79 |     183 |            669 |    942 |          1,607 |  11,228 | 1,525 |

Tasks that need long answers in one language tend to need them in the other (Spearman correlation 0.61).

![Scatter plot of average output tokens per task](tokens.svg)

*Quartiles, means and correlation computed with [stats_desc](https://ailang.sunholo.com/docs/packages/sunholo/stats_desc). Chart drawn with [plot_spec](https://ailang.sunholo.com/docs/packages/sunholo/plot_spec) and [svg_plot](https://ailang.sunholo.com/docs/packages/sunholo/svg_plot).*

## Limits

- A run is one attempt. Setups tried each task one to three times, so a single task's pass rate is coarse.
- The file adds single-call runs and agent runs together for each setup and task. They cannot be separated here.
- Runs that failed for outside reasons, such as an API error, count as failures in the file.
- Tasks were chosen by the AILANG project. They are not a random sample of programming work.
- The intervals come from 2,000 bootstrap resamples of tasks with a fixed seed.
