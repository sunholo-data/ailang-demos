# AILANG and Python on the same benchmark tasks

AILANG benchmark release {{version}}, published {{timestamp}}.

**AILANG packages did all the analysis on this page.** An AILANG program read the data, cleaned it, ran the statistics, drew the charts and wrote the page. This is a demo of those packages, not a new benchmark result.

Source: [`docs/static/benchmarks/latest.json`]({{url}}) at commit `{{commit}}`.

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

The file holds {{runs}} AILANG and Python runs of {{tasks}} tasks by {{models}} model setups. A model setup is a model plus the way it was run. Most setups did not run every task in both languages, so a plain average would compare different tasks. Everything about pass rates below uses only the {{pairs}} cases where the same setup ran the same task in both languages. They cover {{overallTasks}} tasks and {{modelsPaired}} setups.

{{{totalsTable}}}

## Overall

{{#if clear}}Averaged over tasks, AILANG's pass rate is {{overallDiff}} points from Python's (95% interval {{overallLo}} to {{overallHi}}, Wilcoxon signed-rank p = {{overallP}}, {{overallTasks}} tasks).{{else}}There is no clear overall difference. Averaged over tasks, AILANG's pass rate differs from Python's by {{overallDiff}} points, and the 95% interval runs from {{overallLo}} to {{overallHi}} (Wilcoxon signed-rank p = {{overallP}}, {{overallTasks}} tasks, {{overallDiffering}} of them with any difference). That does not show the two are equal; this data cannot tell.{{/if}}

![Histogram of the pass rate difference per task](histogram.svg)

*Test and interval computed with [hypothesis](https://ailang.sunholo.com/docs/packages/sunholo/hypothesis). Chart drawn with [plot_spec](https://ailang.sunholo.com/docs/packages/sunholo/plot_spec) and [svg_plot](https://ailang.sunholo.com/docs/packages/sunholo/svg_plot).*

## By tier

Counts of runs, for description only. Tiers contain different tasks and were run by different setups, so do not compare one tier with another.

{{{tierTable}}}

*Joined and grouped with [table_verbs](https://ailang.sunholo.com/docs/packages/sunholo/table_verbs), and checked with [duckdb](https://ailang.sunholo.com/docs/packages/sunholo/duckdb).*

## By model setup

Setups with at least {{minTasks}} shared tasks, in alphabetical order. {{smallModels}} setups had fewer and are left out. "Differ" is the number of tasks where the two pass rates differ. The p-value is adjusted for testing {{tested}} setups at once (Benjamini-Hochberg).

{{{modelTable}}}

![Pass rate difference by model setup with 95% intervals](intervals.svg)

*Tests, intervals and adjusted p-values computed with [hypothesis](https://ailang.sunholo.com/docs/packages/sunholo/hypothesis). Chart drawn with [scales](https://ailang.sunholo.com/docs/packages/sunholo/scales) and [color](https://ailang.sunholo.com/docs/packages/sunholo/color).*

{{#if anyStandOut}}After adjustment, {{standOutCount}} of {{tested}} setups show a difference: {{standOut}}. {{else}}After adjustment, no setup shows a difference. {{/if}}Where few tasks differ, the p-value says little either way.

This table does not rank models. The setups ran different sets of tasks.

## Output length

Average output tokens per task, for the {{tokenTasks}} tasks with runs in both languages. These averages come straight from the file and cover all runs of a task, so the mix of models behind the two columns differs. Treat them as a description, not a comparison.

{{{tokenTable}}}

Tasks that need long answers in one language tend to need them in the other (Spearman correlation {{tokenCorr}}).

![Scatter plot of average output tokens per task](tokens.svg)

*Quartiles, means and correlation computed with [stats_desc](https://ailang.sunholo.com/docs/packages/sunholo/stats_desc). Chart drawn with [plot_spec](https://ailang.sunholo.com/docs/packages/sunholo/plot_spec) and [svg_plot](https://ailang.sunholo.com/docs/packages/sunholo/svg_plot).*

## Limits

- A run is one attempt. Setups tried each task one to three times, so a single task's pass rate is coarse.
- The file adds single-call runs and agent runs together for each setup and task. They cannot be separated here.
- Runs that failed for outside reasons, such as an API error, count as failures in the file.
- Tasks were chosen by the AILANG project. They are not a random sample of programming work.
- The intervals come from {{draws}} bootstrap resamples of tasks with a fixed seed.
