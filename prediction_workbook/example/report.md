# From a raw table to a judged prediction

Penguins, and a simulated trial. An AILANG program did all the analysis, drew the charts and wrote this report. Python then repeated the work as a check. Random seed 2026.

- **Sex:** right for 72 of 80 rows from birds the model had never seen (90%, 95% interval 83% to 96%).
- **Body mass:** typical error 268 g, against 804 g for always guessing the mean.
- **Groups:** 2 groups separate best. There are 3 species.
- **Survival (simulated):** hazard ratio 0.65; the true value is 0.6.
- **Python:** 313 of 316 numbers agree to one part in a billion. Every other gap has a known reason, listed in part 7.

## 1. The data

The Palmer Penguins table: 344 rows measured near Palmer Station, Antarctica, 2007 to 2009, free to use (CC0). 2 rows have no measurements and 9 have no recorded sex. They are left out, so 333 rows remain.

38 bird IDs appear twice. The same bird in both training and test data would make the scores look better than they are, so birds are split, not rows.

|          | Rows | Birds |
| -------- | ---: | ----: |
| Training |  253 |   221 |
| Test     |   80 |    74 |

Means, scales, components, groups and models are learned from the training rows only. Choices between models use 5-fold cross-validation inside the training rows, and each fold learns its own means and scales. The test rows are scored once, at the end.

## 2. Groups, without labels

The four measurements are scaled and reduced to two principal components, which keep 88% of the variation. k-means then looks for groups, keeping the best of 20 random starts. It is not told species or sex. The silhouette says how separate the groups are (1 is best). The agreement with species was calculated afterwards, as the adjusted Rand index: 1 is the same grouping, 0 is chance.

| Groups         | Silhouette | Spread within groups | Agreement with species |
| -------------- | ---------: | -------------------: | ---------------------: |
| 2 **(chosen)** |      0.602 |                307.3 |                   0.66 |
| 3              |      0.536 |                176.5 |                   0.76 |
| 4              |      0.507 |                119.3 |                   0.59 |
| 5              |      0.475 |                 86.7 |                   0.50 |
| 6              |      0.450 |                 73.0 |                   0.43 |

Compared with the species afterwards:

With 2 groups:

| Species   | Group 1 | Group 2 |
| --------- | ------: | ------: |
| Adelie    |       0 |     103 |
| Chinstrap |       0 |      54 |
| Gentoo    |      96 |       0 |

With 3 groups:

| Species   | Group 1 | Group 2 | Group 3 |
| --------- | ------: | ------: | ------: |
| Adelie    |      21 |       0 |      82 |
| Chinstrap |      49 |       0 |       5 |
| Gentoo    |       0 |      96 |       0 |

The 80 test rows, placed in the nearest of the 2 groups: Adelie 0 / 43; Chinstrap 0 / 14; Gentoo 23 / 0.

![Training birds by group](groups.svg)

## 3. Male or female?

Logistic regression, chosen by the lowest log loss in cross-validation:

| Uses                                                                         | Log loss | Standard error |  AUC |
| ---------------------------------------------------------------------------- | -------: | -------------: | ---: |
| body mass                                                                    |    0.591 |          0.011 | 0.75 |
| 2 principal components of bill length, bill depth, flipper length, body mass |    0.434 |          0.018 | 0.88 |
| bill length, bill depth, flipper length, body mass                           |    0.246 |          0.051 | 0.98 |
| bill length, bill depth, flipper length, body mass, species **(chosen)**     |    0.238 |          0.057 | 0.98 |

The chosen model, fitted on all training rows. Measurements are scaled, so a coefficient is the effect of one standard deviation on the log odds of being male. Species are compared with Adelie.

| Column         | Coefficient | Standard error |       p |
| -------------- | ----------: | -------------: | ------: |
| intercept      |        4.04 |           1.50 |   0.007 |
| bill length    |        2.59 |           0.77 | < 0.001 |
| bill depth     |        3.77 |           0.83 | < 0.001 |
| flipper length |        0.57 |           0.75 |   0.444 |
| body mass      |        4.76 |           1.02 | < 0.001 |
| Chinstrap      |       -6.05 |           1.83 | < 0.001 |
| Gentoo         |       -6.92 |           3.09 |   0.025 |

It fits far better than no model at all: likelihood-ratio chi-squared 260.1 on 6 degrees of freedom, p < 0.001.

**On the 80 test rows** it is right 72 times.

| Score                         | Model |   95% interval | Guessing |
| ----------------------------- | ----: | -------------: | -------: |
| Accuracy                      | 0.900 | 0.827 to 0.963 |    0.463 |
| AUC                           | 0.966 | 0.924 to 0.994 |    0.500 |
| Log loss (lower is better)    | 0.253 |                |    0.694 |
| Precision                     | 0.949 |                |          |
| Recall                        | 0.860 |                |          |
| F1                            | 0.902 |                |          |
| Matthews correlation          | 0.804 |                |          |
| Precision-recall AUC          | 0.976 |                |          |
| Brier score (lower is better) | 0.073 |                |          |

|        | Called male | Called female |
| ------ | ----------: | ------------: |
| Male   |          37 |             6 |
| Female |           2 |            35 |

Guessing gives every bird the share of males among the training rows. The intervals come from 2,000 resamples of the test birds.

## 4. How heavy?

Least squares, chosen by the lowest root mean squared error (RMSE) in cross-validation:

| Uses                                                               | RMSE, g | Standard error | R squared |
| ------------------------------------------------------------------ | ------: | -------------: | --------: |
| flipper length                                                     |   413.4 |           18.3 |      0.73 |
| 2 principal components of bill length, bill depth, flipper length  |   481.5 |           15.1 |      0.64 |
| bill length, bill depth, flipper length, species                   |   330.9 |           15.7 |      0.83 |
| bill length, bill depth, flipper length, species, sex **(chosen)** |   302.5 |           10.8 |      0.86 |

| Column         | Coefficient | Standard error |       p |
| -------------- | ----------: | -------------: | ------: |
| intercept      |      3732.9 |           81.6 | < 0.001 |
| bill length    |       113.2 |           44.5 |   0.011 |
| bill depth     |       103.5 |           48.4 |   0.033 |
| flipper length |       207.7 |           47.0 | < 0.001 |
| Chinstrap      |      -260.7 |           94.1 |   0.006 |
| Gentoo         |       952.4 |          155.1 | < 0.001 |
| male           |       433.6 |           56.7 | < 0.001 |

In grams. The condition number of the design is 15.1, so the columns do not overlap enough to make the fit unstable.

**On the 80 test rows:**

| Score                  | Model | 95% interval | Guessing the mean |
| ---------------------- | ----: | -----------: | ----------------: |
| RMSE, g                |   268 |   226 to 305 |               804 |
| Mean absolute error, g |   210 |              |                   |
| R squared              | 0.882 |              |                   |

Each prediction comes with a 95% range. 77 of 80 test masses (96%) fall inside theirs.

![Measured against predicted body mass](mass.svg)

## 5. How much was luck of the split?

The same steps on 20 other random splits of the birds, model choice included:

| Test score         | This split | Lowest | Middle | Highest |
| ------------------ | ---------: | -----: | -----: | ------: |
| Accuracy, sex      |      0.900 |  0.825 |  0.909 |   0.952 |
| AUC, sex           |      0.966 |  0.945 |  0.973 |   0.991 |
| RMSE, body mass, g |        268 |    253 |    288 |     332 |

Cross-validation picked the same model as above in 20 of 20 splits for sex and 20 of 20 for mass.

## 6. Survival, with a known answer

**These people are simulated.** That makes it possible to check the estimates against the truth. 300 people, 150 per group, with Weibull survival times (shape 1.4, scale 300 days). Treatment multiplies the risk of death at any moment by 0.6. Some people leave early, and follow-up ends after 730 days, so 49 deaths are never seen.

|                                 | Estimate |   95% interval | Truth |
| ------------------------------- | -------: | -------------: | ----: |
| Control, alive after 180 days   |    0.611 | 0.526 to 0.686 | 0.613 |
| Treated, alive after 180 days   |    0.702 | 0.620 to 0.770 | 0.746 |
| Control, alive after 365 days   |    0.288 | 0.214 to 0.366 | 0.268 |
| Treated, alive after 365 days   |    0.451 | 0.366 to 0.531 | 0.454 |
| Control, median days            |      233 |     189 to 269 |   231 |
| Treated, median days            |      311 |     278 to 379 |   333 |
| Hazard ratio, treated / control |    0.651 | 0.506 to 0.837 | 0.600 |

The log-rank test for any difference gives chi-squared 11.34, p < 0.001.

![Survival curves](survival.svg)

One trial can be lucky. So the trial was simulated 500 more times, counting how often each 95% interval held the truth. If the intervals are right, almost all counts lie between 462 and 487.

| Interval for        | Held the truth | Share |
| ------------------- | -------------: | ----: |
| Control at 180 days |            477 | 95.4% |
| Treated at 180 days |            478 | 95.6% |
| Control at 365 days |            480 | 96.0% |
| Treated at 365 days |            473 | 94.6% |
| Hazard ratio        |            467 | 93.4% |

The average estimated log hazard ratio was -0.516; the truth is -0.511.

## 7. Next to Python

The same steps in Python 3.13.7, scikit-learn 1.10.0, statsmodels 0.15.0, lifelines 0.30.3, scipy 1.18.1, numpy 2.3.5, pandas 2.3.3. Python reads the raw table itself and gets only the list of which rows went where, the names of the chosen models and the simulated people.

313 of 316 numbers agree to within one part in a billion; the largest gap among them is 1.3e-12 of the value. The others:

| Number                               | AILANG   | Python   | Size   | Reason                                                |
| ------------------------------------ | -------- | -------- | ------ | ----------------------------------------------------- |
| `groups.k6.agreement` (largest of 3) | 0.431308 | 0.420463 | 0.0108 | best of 20 random starts here, of 200 in scikit-learn |

### Different by default

Here the libraries' own defaults give another answer. With the same convention they agree and are counted above.

| Number              | AILANG     | Python     | Size    | Reason                                                                                       |
| ------------------- | ---------- | ---------- | ------- | -------------------------------------------------------------------------------------------- |
| `sex.lr.chi2`       | 260.110356 | 260.110356 | 5.3e-8  | statsmodels fits the intercept-only model by iteration; the formula used here is exact       |
| `sex.lr.p`          | 2.8e-53    | 2.8e-53    | 7.4e-61 | the same                                                                                     |
| `sex.test.auc`      | 0.966059   | 0.947832   | 0.0182  | no penalty here; scikit-learn's `LogisticRegression` shrinks coefficients unless told not to |
| `sex.test.prAuc`    | 0.975537   | 0.975784   | 2.5e-4  | straight lines between points here; `average_precision_score` uses steps                     |
| `sex.test.logLoss`  | 0.253017   | 0.302208   | 0.0492  | no penalty here; scikit-learn's `LogisticRegression` shrinks coefficients unless told not to |
| `mass.aic`          | 3604.740   | 3602.740   | 2.00    | `glm` counts the error variance as a parameter: + 2                                          |
| `mass.bic`          | 3633.007   | 3627.474   | 5.53    | the same: + log(training rows)                                                               |
| `survival.cox.beta` | -0.429300  | -0.428678  | 6.2e-4  | Efron's method for tied days here and in lifelines; statsmodels uses Breslow's               |
| `survival.cox.se`   | 0.128406   | 0.128407   | 9.4e-7  | the same                                                                                     |
| `survival.cox.p`    | 8.3e-4     | 8.4e-4     | 1.5e-5  | the same                                                                                     |

### Random intervals

Both sides draw their own 2,000 resamples, so these cannot match exactly.

| Number                 | AILANG     | Python     | Size    | Reason                     |
| ---------------------- | ---------- | ---------- | ------- | -------------------------- |
| `sex.test.accuracy.lo` | 0.827160   | 0.827160   | 0       | different random resamples |
| `sex.test.accuracy.hi` | 0.962512   | 0.962512   | 0       | different random resamples |
| `sex.test.auc.lo`      | 0.924257   | 0.921946   | 0.00231 | different random resamples |
| `sex.test.auc.hi`      | 0.993752   | 0.994217   | 4.6e-4  | different random resamples |
| `mass.test.rmse.lo`    | 226.420737 | 227.213354 | 0.793   | different random resamples |
| `mass.test.rmse.hi`    | 304.676734 | 308.311259 | 3.63    | different random resamples |

## What this does not show

- This is one small table from three islands and three seasons. The scores say nothing about penguins elsewhere.
- The groups are a description, not a test. Species was used only to look at them afterwards.
- p-values were computed after choosing the model on the same rows, so they are somewhat too small.
- Hazard ratios here compare two groups. They are not adjusted for anything else.
