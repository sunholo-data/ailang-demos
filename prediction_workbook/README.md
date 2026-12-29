# From a raw table to a judged prediction

A command-line workbook that takes a table of penguins and ends with predictions, scored on birds the models never saw. It also does a survival analysis on simulated people, where the right answer is known. Then it repeats everything in scikit-learn, statsmodels and lifelines and lists every difference.

[Read the report it makes](https://www.sunholo.com/ailang-demos/prediction_workbook/), also [as Markdown](example/report.md).

## Run it

You need the AILANG release in [`.ailang-version`](.ailang-version) and [`uv`](https://docs.astral.sh/uv/), which fetches Python and its packages.

```bash
cd prediction_workbook
ailang lock
./run.sh
```

This writes `out/report.md`, the same as a web page (`out/report.html`), and three charts, and ends with an error if a number differs from Python without a known reason. `./run.sh alone` leaves Python out. `./run.sh --seed 7` uses another split and other simulated people.

## What it does

1. **Split.** 38 bird IDs appear twice, in different seasons. All rows of a bird go to the same side.
2. **Prepare.** Means, scales and principal components are learned from training rows only, and again inside every cross-validation fold.
3. **Group** similar birds without telling the program species or sex.
4. **Predict sex** (logistic regression) and **body mass** (least squares). Cross-validation on the training birds picks one of four models for each. The test birds are scored once.
5. **Repeat** on 20 other splits, to show how much of a score is luck.
6. **Survival analysis** of a simulated trial, compared with the true values, and 500 more trials to check that 95% intervals hold the truth about 95% of the time.
7. **Compare** 316 numbers with Python.

One test replaces every test row with wrong values and checks that nothing learned changes.

## Results

333 usable rows, 80 of them for testing, seed 2026:

- Sex: 72 of 80 right (95% interval 83% to 96%). On 20 other splits, 83% to 95%.
- Body mass: typical error 268 g, against 804 g for guessing the mean. On other splits, 253 to 332 g.
- Survival: estimated hazard ratio 0.65 (0.51 to 0.84). The truth is 0.60.

This is one small table. The scores say nothing about penguins elsewhere.

## Differences from Python

313 of 316 numbers agree to one part in a billion. The other three belong to one k-means result, for 6 groups: the better grouping is rare, and 20 random starts did not find it. scikit-learn found it with 200. In a separate check on the same points, both scikit-learn's own starts and plain k-means++ starts reached it about 1 time in 100, and scikit-learn could not improve on the AILANG result from where it stopped.

Some library defaults also give other answers. The report lists each with its size and reason:

| | Reason |
|---|---|
| AIC, BIC | `glm` counts the error variance as a parameter; statsmodels does not |
| Logistic regression | scikit-learn shrinks coefficients by default; `glm` does not |
| Precision-recall area | Straight lines between points, against steps in `average_precision_score` |
| Cox model | Tied days: Efron's method here and in lifelines, Breslow's in statsmodels |
| Likelihood-ratio test | statsmodels fits the empty model by iteration; the exact formula is used here |

The 95% intervals of the test scores come from random resamples, so they are reported but not checked.

## Where each package is used

| Package | Used for |
|---|---|
| `ml_split` | Test birds, cross-validation folds, resamples |
| `ml_preprocess` | Scaling, principal components for training and test birds, species columns |
| `ml_cluster` | k-means with 20 starts, silhouette, placing test birds in groups |
| `ml_metrics` | Every score, and the agreement of groups with species |
| `glm` | Both models, prediction intervals |
| `linalg` | Condition number, a second calculation of the components |
| `ndarray` | Design matrices and projections |
| `distributions` | Simulated times, expected range of the interval check |
| `special_math` | p-value of the likelihood-ratio test |
| `survival` | Survival curves, medians, log-rank test, hazard ratio |
| `testing_utils` | Assertions in the tests |
| `csv`, `prng`, `table_fmt`, `format_num`, `plot_spec`, `svg_plot`, `color`, `markdown`, `template` | Reading, simulating, writing, drawing |

This demo first had to write several of these steps itself. They are now in the packages: splits that keep the rows of one bird together, projection of new rows, k-means with several starts, prediction intervals, a Cox model with Efron's method, and interval bands in charts.

`table_core` and `table_clean` were not needed for one table and eight of its columns.

## Data

[`data/penguins_raw.csv`](data/penguins_raw.csv) is unchanged from [allisonhorst/palmerpenguins](https://github.com/allisonhorst/palmerpenguins), commit `8957207b78d6ccd1b4654a9dd9c9041b657478ab`, `inst/extdata/penguins_raw.csv`. SHA-256: `144f623143c9360fd77322a4f86acb06dc198814dbd2669724c63e6457b907bd`. Licence: [CC0 1.0](data/LICENSE-CC0.md). Collected by Kristen Gorman and the Palmer Station Long Term Ecological Research program; packaged by Allison Horst, Alison Hill and Kristen Gorman.

In 8 of the 38 pairs the recorded sex differs, so some IDs may cover two birds. They are kept together anyway.

The survival data are simulated by [`survive.ail`](survive.ail).

## Checks

```bash
ailang test --package .
./run.sh
```

Results on 29 December 2026, AILANG v1.8.0, macOS on Apple silicon:

- 24 tests pass.
- [A CI job](../.github/workflows/prediction-workbook.yml) runs the tests, the comparison with Python and seed 7 on Linux, and requires the same report and charts as in [`example/`](example/).
- 313 of 316 numbers agree with Python 3.13.7, scikit-learn 1.10.0, statsmodels 0.15.0, lifelines 0.30.3, SciPy 1.18.1, NumPy 2.3.5 and pandas 2.3.3. The versions are pinned in [`checks/python_side.py`](checks/python_side.py). Seeds 1 and 7 also have no unexplained difference.
- Changing one of Python's numbers by one part in a million makes the run fail, as it should.
- The report and charts are identical with `AILANG_COMPILE` off, `on` and `always`. The report step took 8.4 s, 6.2 s and 2.0 s (Apple M4 Max, medians of seven, three and three runs, other work running; the first with `survival` 0.2.0, which is as fast when interpreted). `on` gains less because AILANG v1.8.0 stops compiling before it reaches the survival part ([ailang #3049](https://github.com/sunholo-data/ailang/issues/3049)).

## Licence

The code is under the [Apache License 2.0](LICENSE). The penguin table has its own terms, given above.
