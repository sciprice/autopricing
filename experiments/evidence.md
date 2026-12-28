# Evidence-aware monitoring under stockouts

## Protocol fixed before scoring

Repeat the [hierarchy experiment](hierarchy.md) on fresh catalogs with
seeds 15–17 at 100, 1,000 and 10,000 products. Keep the eight prior policies,
weekly panel cost, 16 weeks starting 2025-06-23, business rules, nine cases
and 30 holdout paths per catalog. Add three variants of the hierarchy.

- Corrected only keeps the prior thresholds. For recorded sales at the
  stock cap, replace that arm's count by the conditional Poisson mean given
  sales at least as large as the cap, using the pre-existing forecast for
  that price and exposure. Missing records stay missing.
- Calibrated only keeps the prior complete-pair observations. Require at
  least 24 usable item-weeks globally, 12 per category and two per product.
  Pool at most four completed weeks. Require a catalog or category slope
  loss above 0.40 or an absolute item error above 0.20 and a standardized
  score above the calibrated threshold. Keep the prior two-calm recovery.
- Evidence combines correction with the same evidence gates and separately
  calibrated thresholds. No rule sees uncensored counts or evaluation labels.

Target at most 5% of 16-week control paths with any alarm. Allocate 2% to
catalog, 2% to category and 1% to item screens. Calibrate each size on
separate stable and volume-surge simulations, 50 paths per control per
catalog. Use the stricter of the two empirical upper cutoffs per family
over path maxima across all eligible looks and members. Freeze thresholds
before scoring. Report held-out alarm rates, missed changes, response
error, net contribution, downside, budget and targeting. No retuning.

## Reproduce

Run with uv and Python 3.14 on macOS or Linux.

```sh
uv run --locked --script experiments/evidence.py
```

The new script lock isolates SciPy 1.18.1, NumPy 2.5.5 and OR-Tools
9.15.6755. The installed package, project lock and previous experiment
lock are unchanged. The runner prints tables on stdout and solver status,
gap and seconds on stderr. This is a separate experiment outside ordinary CI.

## Measurement and calibration

Each item can be tested at one dollar below and above list. The mean for
each arm is forecast weekly demand at that price divided by four. The
monitor only gets recorded sales and caps. For a Poisson variable X with
forecast mean m and cap c, use

```text
E[X | X >= c] = m * P(X >= c - 1) / P(X >= c)
```

Use [SciPy pdtrc](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.pdtrc.html)
for the tails, using probability one for the numerator tail at c = 1.
This is model-based imputation. If the forecast slope is stale, the correction
can pull observations toward the very forecast being tested. It uses no
hidden sales. All monitored methods pay the same observation costs.

The calibrated screens pool the previous four completed weeks or the shorter
available prefix. Use the same working variance and centered regression
loss calculation as the category screen in the linked study. Catalog and
category statistics divide the centered residual sum by its working standard
error. The product statistic divides the absolute residual sum by its working
standard error. Insufficient information or effects below threshold produce
a score of zero. The catalog alarm clears after two consecutive eligible
looks below 0.20. Category and item screens can restore list prices in pairs
when the catalog fallback is inactive. Recovery, price-change limits, capacity
repair and all selling and panel costs follow the prior benchmark.

Use NumPy default_rng seeded with [45, size, catalog seed, path, surge flag]
for controls. The surge multiplies base demand by 1.2 from week 5 without a
change in the underlying price slopes. For each family, record the largest
score over all 16 decisions and members. Of 150 maxima per control, take
the 148th smallest for the 2% screens and the 150th for the 1% screen.
Use strict exceedance. Calibration may give a zero cutoff when no eligible
statistic is positive. Report cutoffs in catalog, category, item order.

The separate evaluation streams use [43, size, catalog seed, path] for
selling shocks and [44, size, catalog seed, path, case index] for panels.
All methods share case inputs. Each case contains 90 held-out paths per size,
conditional on the same three catalogs used in calibration. This tests new
paths, not transfer to new catalogs. The target concerns any alarm over a
whole path. It is not a guarantee for other catalogs, drift patterns or
observation processes. A single path changes a reported rate by 1.11
percentage points. No thresholds were changed after seeing the holdout.

## Reading the tables

The eight previous policies use the same [hierarchy definitions](hierarchy.md).
Corrected, Calibrated and Evidence refer to the variants above. The calibrated
comparison bundles minimum evidence, a longer global window and calibration.

- Usable is the percentage of item-weeks with a response. MAE measures absolute
  error in fractional demand response per dollar, in percentage points. Raw
  excludes censored pairs. Compare Corrected with Capped on the same recorded
  pairs. Capped uses recorded sales as if uncensored and is a diagnostic only.
  Truth enters scoring after the weekly decisions.
- Alarm is the percentage of paths with any catalog fallback, category or item
  flag. It measures false alarms in Stable and Surge. Miss counts paths without
  an active intervention or flag in weeks 6–16, or 6–8 for Temporary. An
  unrelated flag can count as a hit. Reach and Spill show the percentage of
  affected and unaffected adaptive price moves changed during the evaluation
  window. Dashes mark inapplicable measures.
- Net and P05 are the mean and fifth percentile of paired 16-week contribution
  changes relative to holding. Window uses weeks 5–16 or 5–8 for Temporary.
  Monitoring costs are deducted. Loss counts paths below holding. Budget and
  Rationing count weekly markdown overruns and fulfillment rationing. These
  entries are percentages. Loss and budget comparisons allow a millionth of a
  cent for rounding.

## Interpretation

The calibrated rules sharply reduced stable-market alarms. At 100 products,
the prior hierarchy flagged 74 of 90 paths. Correction alone flagged 58,
calibration alone one and the combined policy two. In the volume surge the
combined policy flagged seven paths (7.78%), above the 5% target. Calibration
alone also exceeded the target at 1,000 products in Surge (8.89%). Treat these
as observed failures to meet the target. The small number of catalogs and
paths limits inference about the underlying rates.

At 1,000 products in Cluster, the combined policy reduced Spill from 40.21%
to 1.08% while Reach fell from 68.87% to 64.46%. Net contribution rose
from +1.60% to +1.94% versus holding. At 10,000, the corresponding net
improvement was only 0.01 percentage point. Scattered shifts remained
difficult. At 10,000 in Local, the combined policy reached 4.09% of affected
moves and changed 3.79% of unaffected ones. A path-level alarm can look
successful despite weak targeting.

There is a cost to waiting for stronger evidence. At 10,000 during Sudden,
the combined policy earned +0.63% over the whole horizon but −0.08% during
the changed weeks, versus +0.83% and +0.18% for the previous hierarchy.
At 100 the combined policy finished below holding in 21.11% of sudden
paths. No single policy dominates. Keep the calibration comparison and
challenge the imputation model on unseen catalogs before considering an
automatic response. None of the simulated gains establish realized profit.

Correction increased Stable coverage from about 21% to about 25.5% of
item-weeks. Yet its mean absolute response error exceeded the capped-sales
diagnostic in all 27 size and case combinations on the same observations.
For example, at 10,000 in Stable the errors were 21.37 versus 20.92 percentage
points. The conditional expectation assumes the forecast Poisson mean, while
actual intensity varies. It also targets a conditional count mean, whereas
this diagnostic measures absolute error in the underlying fractional response.
Do not interpret the improvement in alarm rates as proof of better demand
estimates.

## Local evidence

Both runs proved all 27 planning optima per run on Apple M4 Pro, macOS
27.2.1, Python 3.14.6. The repeat at d640865 below adds the same-sample
capped-sales diagnostic and missingness and future-observation checks.
All alarm diagnostics and all combined-policy outcomes matched at displayed
precision. Five of 297 economic rows differed by 0.01 percentage point each
in one column at 10,000 items. Parallel search can choose different tied
optima. The runs overlapped, so no timing conclusions follow.

The runner checks 13 small enumerations, forecast and shipment ledgers,
monitor transitions, independent forecast recovery, stockout tails against
hand calculations at caps one and two (relative tolerance 1e-12), equality
below the cap, missing masks and no intervention on an empty panel. Changing
future records must leave decisions through that week identical.

### 100 products

Complete pairs thresholds were 3.1696, 3.1312, 4.4095.

Corrected thresholds were 2.5677, 3.0342, 4.4904.

| Case | Raw usable | Corrected usable | Raw MAE | Corrected MAE | Capped MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stable | 21.35 | 25.60 | 20.50 | 20.81 | 20.38 |
| Surge | 20.40 | 25.50 | 21.82 | 21.83 | 21.80 |
| Sudden | 21.35 | 25.46 | 20.59 | 20.97 | 20.49 |
| Gradual | 21.52 | 25.62 | 20.56 | 20.93 | 20.43 |
| Temporary | 21.31 | 25.46 | 20.51 | 20.86 | 20.40 |
| Local | 21.38 | 25.49 | 20.68 | 20.98 | 20.56 |
| Flat | 21.77 | 25.35 | 20.17 | 21.19 | 19.80 |
| Cluster | 21.46 | 25.56 | 20.50 | 20.89 | 20.40 |
| Sparse | 21.39 | 25.56 | 20.49 | 20.85 | 20.45 |

| Case | Policy | Alarm | Miss | Reach | Spill |
| --- | --- | ---: | ---: | ---: | ---: |
| Stable | Hierarchy | 82.22 | — | — | 33.87 |
| Stable | Corrected | 64.44 | — | — | 20.94 |
| Stable | Calibrated | 1.11 | — | — | 0.03 |
| Stable | Evidence | 2.22 | — | — | 0.04 |
| Surge | Hierarchy | 87.78 | — | — | 43.30 |
| Surge | Corrected | 77.78 | — | — | 28.43 |
| Surge | Calibrated | 4.44 | — | — | 0.18 |
| Surge | Evidence | 7.78 | — | — | 1.23 |
| Sudden | Hierarchy | 100.00 | 0.00 | 84.79 | — |
| Sudden | Corrected | 100.00 | 0.00 | 83.04 | — |
| Sudden | Calibrated | 100.00 | 0.00 | 61.64 | — |
| Sudden | Evidence | 98.89 | 1.11 | 69.14 | — |
| Gradual | Hierarchy | 100.00 | 0.00 | 74.94 | — |
| Gradual | Corrected | 100.00 | 0.00 | 70.87 | — |
| Gradual | Calibrated | 94.44 | 5.56 | 38.56 | — |
| Gradual | Evidence | 100.00 | 0.00 | 49.32 | — |
| Temporary | Hierarchy | 98.89 | 2.22 | 68.99 | — |
| Temporary | Corrected | 100.00 | 1.11 | 68.89 | — |
| Temporary | Calibrated | 82.22 | 52.22 | 16.16 | — |
| Temporary | Evidence | 92.22 | 26.67 | 29.93 | — |
| Local | Hierarchy | 97.78 | 3.33 | 65.02 | 64.00 |
| Local | Corrected | 92.22 | 8.89 | 50.54 | 50.45 |
| Local | Calibrated | 14.44 | 85.56 | 3.24 | 3.15 |
| Local | Evidence | 27.78 | 72.22 | 9.25 | 9.06 |
| Flat | Hierarchy | 100.00 | 0.00 | 84.49 | — |
| Flat | Corrected | 100.00 | 0.00 | 83.18 | — |
| Flat | Calibrated | 98.89 | 1.11 | 63.84 | — |
| Flat | Evidence | 100.00 | 0.00 | 68.47 | — |
| Cluster | Hierarchy | 95.56 | 4.44 | 65.03 | 56.65 |
| Cluster | Corrected | 93.33 | 6.67 | 56.00 | 46.44 |
| Cluster | Calibrated | 38.89 | 61.11 | 9.26 | 1.60 |
| Cluster | Evidence | 51.11 | 48.89 | 16.84 | 8.35 |
| Sparse | Hierarchy | 87.78 | 12.22 | 48.34 | 45.09 |
| Sparse | Corrected | 76.67 | 23.33 | 34.53 | 32.81 |
| Sparse | Calibrated | 10.00 | 90.00 | 0.74 | 0.50 |
| Sparse | Evidence | 14.44 | 85.56 | 2.80 | 2.61 |

| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Stable | Greedy | 2.98 | 2.97 | 2.55 | 0.00 | 12.85 | 14.72 |
| Stable | Standard | 3.60 | 3.59 | 3.17 | 0.00 | 33.54 | 17.99 |
| Stable | Risk | 1.05 | 1.04 | 0.84 | 0.00 | 0.00 | 34.65 |
| Stable | Adaptive | 2.90 | 2.88 | 2.49 | 0.00 | 0.00 | 14.31 |
| Stable | Monitor-hold | 2.02 | 1.89 | 1.10 | 0.00 | 0.00 | 13.61 |
| Stable | Monitor-risk | 2.02 | 1.87 | 1.16 | 0.00 | 0.00 | 16.88 |
| Stable | Hierarchy | 2.02 | 1.87 | 1.16 | 0.00 | 0.00 | 16.88 |
| Stable | Corrected | 2.29 | 2.17 | 1.55 | 0.00 | 0.00 | 15.83 |
| Stable | Calibrated | 2.70 | 2.69 | 2.29 | 0.00 | 0.00 | 14.31 |
| Stable | Evidence | 2.70 | 2.69 | 2.29 | 0.00 | 0.00 | 14.31 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 77.29 |
| Surge | Greedy | 2.79 | 2.73 | 2.33 | 0.00 | 3.40 | 78.19 |
| Surge | Standard | 3.27 | 3.15 | 2.73 | 0.00 | 8.96 | 79.10 |
| Surge | Risk | 0.38 | 0.16 | 0.27 | 0.00 | 0.00 | 82.64 |
| Surge | Adaptive | 2.75 | 2.69 | 2.16 | 0.00 | 0.00 | 77.99 |
| Surge | Monitor-hold | 1.70 | 1.45 | 0.85 | 0.00 | 0.00 | 77.99 |
| Surge | Monitor-risk | 1.59 | 1.29 | 0.81 | 0.00 | 0.00 | 78.12 |
| Surge | Hierarchy | 1.59 | 1.29 | 0.81 | 0.00 | 0.00 | 78.12 |
| Surge | Corrected | 1.92 | 1.70 | 1.05 | 0.00 | 0.00 | 78.12 |
| Surge | Calibrated | 2.54 | 2.47 | 1.95 | 0.00 | 0.00 | 77.99 |
| Surge | Evidence | 2.52 | 2.44 | 1.95 | 0.00 | 0.00 | 77.99 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Sudden | Greedy | -1.44 | -2.92 | -3.13 | 93.33 | 6.46 | 3.19 |
| Sudden | Standard | -1.43 | -3.11 | -2.86 | 95.56 | 10.00 | 4.10 |
| Sudden | Risk | 0.70 | 0.58 | 0.36 | 0.00 | 0.00 | 26.39 |
| Sudden | Adaptive | -1.39 | -2.83 | -2.79 | 91.11 | 0.00 | 2.99 |
| Sudden | Monitor-hold | 0.28 | -0.43 | -0.02 | 6.67 | 0.00 | 11.32 |
| Sudden | Monitor-risk | 0.67 | 0.07 | 0.28 | 1.11 | 0.00 | 19.86 |
| Sudden | Hierarchy | 0.67 | 0.07 | 0.28 | 1.11 | 0.00 | 19.86 |
| Sudden | Corrected | 0.64 | -0.00 | 0.20 | 1.11 | 0.00 | 18.96 |
| Sudden | Calibrated | 0.11 | -0.77 | -0.54 | 36.67 | 0.00 | 14.24 |
| Sudden | Evidence | 0.31 | -0.50 | -0.32 | 21.11 | 0.00 | 15.69 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Gradual | Greedy | -0.52 | -1.70 | -1.97 | 68.89 | 7.43 | 3.47 |
| Gradual | Standard | -0.38 | -1.72 | -1.67 | 66.67 | 13.40 | 4.44 |
| Gradual | Risk | 0.78 | 0.68 | 0.49 | 0.00 | 0.00 | 27.85 |
| Gradual | Adaptive | -0.50 | -1.64 | -1.69 | 71.11 | 0.00 | 3.26 |
| Gradual | Monitor-hold | 0.57 | -0.07 | 0.17 | 2.22 | 0.00 | 10.21 |
| Gradual | Monitor-risk | 0.91 | 0.36 | 0.50 | 0.00 | 0.00 | 17.50 |
| Gradual | Hierarchy | 0.91 | 0.36 | 0.50 | 0.00 | 0.00 | 17.50 |
| Gradual | Corrected | 0.92 | 0.35 | 0.50 | 0.00 | 0.00 | 16.67 |
| Gradual | Calibrated | 0.35 | -0.45 | -0.74 | 22.22 | 0.00 | 9.93 |
| Gradual | Evidence | 0.61 | -0.10 | 0.07 | 3.33 | 0.00 | 11.88 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Temporary | Greedy | 1.50 | -2.94 | 0.73 | 0.00 | 10.83 | 10.90 |
| Temporary | Standard | 1.92 | -3.13 | 1.17 | 0.00 | 25.83 | 13.61 |
| Temporary | Risk | 0.93 | 0.58 | 0.72 | 0.00 | 0.00 | 32.50 |
| Temporary | Adaptive | 1.46 | -2.86 | 0.81 | 0.00 | 0.00 | 10.69 |
| Temporary | Monitor-hold | 0.85 | -0.97 | 0.26 | 1.11 | 0.00 | 11.94 |
| Temporary | Monitor-risk | 1.07 | -0.65 | 0.62 | 0.00 | 0.00 | 21.53 |
| Temporary | Hierarchy | 1.07 | -0.65 | 0.62 | 0.00 | 0.00 | 21.53 |
| Temporary | Corrected | 1.15 | -0.67 | 0.67 | 0.00 | 0.00 | 20.56 |
| Temporary | Calibrated | 0.75 | -2.52 | -0.01 | 5.56 | 0.00 | 16.39 |
| Temporary | Evidence | 0.83 | -2.05 | 0.19 | 1.11 | 0.00 | 17.64 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Local | Greedy | 1.90 | 1.54 | 0.61 | 0.00 | 10.14 | 6.25 |
| Local | Standard | 2.39 | 1.97 | 1.10 | 0.00 | 24.24 | 7.36 |
| Local | Risk | 0.93 | 0.89 | 0.54 | 0.00 | 0.00 | 31.74 |
| Local | Adaptive | 1.85 | 1.49 | 0.60 | 1.11 | 0.00 | 6.25 |
| Local | Monitor-hold | 0.93 | 0.42 | 0.27 | 0.00 | 0.00 | 9.93 |
| Local | Monitor-risk | 1.20 | 0.77 | 0.65 | 0.00 | 0.00 | 18.47 |
| Local | Hierarchy | 1.20 | 0.77 | 0.65 | 0.00 | 0.00 | 18.47 |
| Local | Corrected | 1.30 | 0.86 | 0.68 | 1.11 | 0.00 | 15.90 |
| Local | Calibrated | 1.63 | 1.25 | 0.48 | 1.11 | 0.00 | 6.67 |
| Local | Evidence | 1.61 | 1.23 | 0.52 | 1.11 | 0.00 | 7.57 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Flat | Greedy | 2.45 | 2.27 | 2.02 | 0.00 | 2.85 | 12.01 |
| Flat | Standard | 2.83 | 2.56 | 2.33 | 0.00 | 7.64 | 12.92 |
| Flat | Risk | 0.06 | -0.27 | -0.03 | 10.00 | 0.00 | 16.46 |
| Flat | Adaptive | 2.47 | 2.31 | 1.82 | 0.00 | 0.00 | 11.81 |
| Flat | Monitor-hold | 0.62 | 0.01 | 0.15 | 0.00 | 0.00 | 11.81 |
| Flat | Monitor-risk | 0.45 | -0.23 | 0.02 | 3.33 | 0.00 | 11.94 |
| Flat | Hierarchy | 0.45 | -0.23 | 0.02 | 3.33 | 0.00 | 11.94 |
| Flat | Corrected | 0.49 | -0.19 | 0.03 | 2.22 | 0.00 | 11.88 |
| Flat | Calibrated | 0.95 | 0.36 | 0.49 | 0.00 | 0.00 | 11.81 |
| Flat | Evidence | 0.85 | 0.22 | 0.45 | 1.11 | 0.00 | 11.81 |
| Cluster | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Cluster | Greedy | 1.89 | 1.52 | 0.55 | 3.33 | 10.90 | 6.04 |
| Cluster | Standard | 2.39 | 1.97 | 0.99 | 1.11 | 24.31 | 7.71 |
| Cluster | Risk | 0.95 | 0.90 | 0.51 | 0.00 | 0.00 | 32.08 |
| Cluster | Adaptive | 1.84 | 1.47 | 0.58 | 2.22 | 0.00 | 6.11 |
| Cluster | Monitor-hold | 1.01 | 0.53 | 0.25 | 1.11 | 0.00 | 10.00 |
| Cluster | Monitor-risk | 1.27 | 0.86 | 0.50 | 0.00 | 0.00 | 17.15 |
| Cluster | Hierarchy | 1.28 | 0.87 | 0.50 | 0.00 | 0.00 | 17.29 |
| Cluster | Corrected | 1.37 | 0.96 | 0.46 | 1.11 | 0.00 | 15.28 |
| Cluster | Calibrated | 1.66 | 1.30 | 0.42 | 2.22 | 0.00 | 6.94 |
| Cluster | Evidence | 1.65 | 1.29 | 0.44 | 1.11 | 0.00 | 8.19 |
| Sparse | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 11.11 |
| Sparse | Greedy | 2.53 | 2.38 | 1.38 | 0.00 | 12.36 | 10.90 |
| Sparse | Standard | 3.13 | 2.95 | 2.00 | 0.00 | 30.49 | 12.92 |
| Sparse | Risk | 1.00 | 0.98 | 0.65 | 0.00 | 0.00 | 33.33 |
| Sparse | Adaptive | 2.46 | 2.30 | 1.37 | 0.00 | 0.00 | 10.42 |
| Sparse | Monitor-hold | 1.52 | 1.23 | 0.53 | 0.00 | 0.00 | 11.18 |
| Sparse | Monitor-risk | 1.64 | 1.37 | 0.88 | 0.00 | 0.00 | 16.74 |
| Sparse | Hierarchy | 1.64 | 1.37 | 0.88 | 0.00 | 0.00 | 16.74 |
| Sparse | Corrected | 1.80 | 1.56 | 0.99 | 0.00 | 0.00 | 15.28 |
| Sparse | Calibrated | 2.26 | 2.10 | 1.17 | 0.00 | 0.00 | 10.49 |
| Sparse | Evidence | 2.24 | 2.08 | 1.16 | 0.00 | 0.00 | 10.97 |

### 1,000 products

Complete pairs thresholds were 0.0000, 3.5223, 4.6652.

Corrected thresholds were 0.0000, 3.1719, 4.6652.

| Case | Raw usable | Corrected usable | Raw MAE | Corrected MAE | Capped MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stable | 21.37 | 25.50 | 20.97 | 21.27 | 20.81 |
| Surge | 20.40 | 25.50 | 22.24 | 22.15 | 22.13 |
| Sudden | 21.36 | 25.51 | 20.97 | 21.35 | 20.83 |
| Gradual | 21.37 | 25.50 | 20.94 | 21.31 | 20.81 |
| Temporary | 21.37 | 25.53 | 20.93 | 21.28 | 20.80 |
| Local | 21.35 | 25.48 | 20.94 | 21.27 | 20.79 |
| Flat | 21.87 | 25.46 | 20.56 | 21.56 | 20.19 |
| Cluster | 21.39 | 25.51 | 20.95 | 21.28 | 20.81 |
| Sparse | 21.32 | 25.48 | 20.97 | 21.27 | 20.81 |

| Case | Policy | Alarm | Miss | Reach | Spill |
| --- | --- | ---: | ---: | ---: | ---: |
| Stable | Hierarchy | 27.78 | — | — | 0.38 |
| Stable | Corrected | 16.67 | — | — | 0.18 |
| Stable | Calibrated | 3.33 | — | — | 0.11 |
| Stable | Evidence | 3.33 | — | — | 0.03 |
| Surge | Hierarchy | 42.22 | — | — | 2.43 |
| Surge | Corrected | 20.00 | — | — | 0.24 |
| Surge | Calibrated | 8.89 | — | — | 0.17 |
| Surge | Evidence | 4.44 | — | — | 0.03 |
| Sudden | Hierarchy | 100.00 | 0.00 | 83.00 | — |
| Sudden | Corrected | 100.00 | 0.00 | 82.05 | — |
| Sudden | Calibrated | 100.00 | 0.00 | 76.53 | — |
| Sudden | Evidence | 100.00 | 0.00 | 75.68 | — |
| Gradual | Hierarchy | 100.00 | 0.00 | 67.73 | — |
| Gradual | Corrected | 100.00 | 0.00 | 64.97 | — |
| Gradual | Calibrated | 100.00 | 0.00 | 61.03 | — |
| Gradual | Evidence | 100.00 | 0.00 | 58.05 | — |
| Temporary | Hierarchy | 100.00 | 0.00 | 67.93 | — |
| Temporary | Corrected | 100.00 | 0.00 | 66.11 | — |
| Temporary | Calibrated | 100.00 | 0.00 | 50.90 | — |
| Temporary | Evidence | 100.00 | 0.00 | 46.39 | — |
| Local | Hierarchy | 98.89 | 1.11 | 44.03 | 44.03 |
| Local | Corrected | 97.78 | 2.22 | 18.83 | 18.73 |
| Local | Calibrated | 73.33 | 26.67 | 18.69 | 19.10 |
| Local | Evidence | 75.56 | 24.44 | 6.26 | 6.09 |
| Flat | Hierarchy | 100.00 | 0.00 | 83.05 | — |
| Flat | Corrected | 100.00 | 0.00 | 82.20 | — |
| Flat | Calibrated | 100.00 | 0.00 | 76.64 | — |
| Flat | Evidence | 100.00 | 0.00 | 75.17 | — |
| Cluster | Hierarchy | 100.00 | 0.00 | 68.87 | 40.21 |
| Cluster | Corrected | 100.00 | 0.00 | 70.64 | 13.55 |
| Cluster | Calibrated | 100.00 | 0.00 | 56.94 | 17.72 |
| Cluster | Evidence | 100.00 | 0.00 | 64.46 | 1.08 |
| Sparse | Hierarchy | 57.78 | 43.33 | 3.69 | 3.98 |
| Sparse | Corrected | 45.56 | 55.56 | 1.26 | 0.84 |
| Sparse | Calibrated | 15.56 | 85.56 | 1.00 | 1.20 |
| Sparse | Evidence | 21.11 | 78.89 | 0.42 | 0.26 |

| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Stable | Greedy | 2.54 | 2.54 | 2.29 | 0.00 | 18.96 | 0.00 |
| Stable | Standard | 3.51 | 3.51 | 3.29 | 0.00 | 30.69 | 0.35 |
| Stable | Risk | 1.24 | 1.24 | 1.18 | 0.00 | 0.00 | 12.85 |
| Stable | Adaptive | 2.80 | 2.80 | 2.57 | 0.00 | 0.00 | 0.07 |
| Stable | Monitor-hold | 2.60 | 2.60 | 2.37 | 0.00 | 0.00 | 0.07 |
| Stable | Monitor-risk | 2.60 | 2.60 | 2.37 | 0.00 | 0.00 | 0.07 |
| Stable | Hierarchy | 2.59 | 2.59 | 2.36 | 0.00 | 0.00 | 0.07 |
| Stable | Corrected | 2.59 | 2.59 | 2.37 | 0.00 | 0.00 | 0.07 |
| Stable | Calibrated | 2.59 | 2.59 | 2.37 | 0.00 | 0.00 | 0.14 |
| Stable | Evidence | 2.60 | 2.60 | 2.37 | 0.00 | 0.00 | 0.07 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 75.00 |
| Surge | Greedy | 2.62 | 2.65 | 2.44 | 0.00 | 4.72 | 75.00 |
| Surge | Standard | 3.16 | 3.04 | 3.01 | 0.00 | 8.54 | 75.21 |
| Surge | Risk | 0.41 | 0.14 | 0.36 | 0.00 | 0.00 | 78.12 |
| Surge | Adaptive | 2.63 | 2.57 | 2.33 | 0.00 | 0.00 | 75.07 |
| Surge | Monitor-hold | 2.39 | 2.32 | 2.11 | 0.00 | 0.00 | 75.07 |
| Surge | Monitor-risk | 2.38 | 2.31 | 2.09 | 0.00 | 0.00 | 75.07 |
| Surge | Hierarchy | 2.37 | 2.29 | 2.07 | 0.00 | 0.00 | 75.07 |
| Surge | Corrected | 2.41 | 2.35 | 2.11 | 0.00 | 0.00 | 75.07 |
| Surge | Calibrated | 2.40 | 2.35 | 2.11 | 0.00 | 0.00 | 75.14 |
| Surge | Evidence | 2.42 | 2.36 | 2.12 | 0.00 | 0.00 | 75.07 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -1.33 | -2.62 | -1.80 | 100.00 | 5.56 | 0.00 |
| Sudden | Standard | -0.98 | -2.48 | -1.41 | 100.00 | 8.54 | 0.21 |
| Sudden | Risk | 0.86 | 0.73 | 0.73 | 0.00 | 0.00 | 4.17 |
| Sudden | Adaptive | -0.91 | -2.15 | -1.30 | 100.00 | 0.00 | 0.07 |
| Sudden | Monitor-hold | 0.35 | -0.39 | 0.26 | 0.00 | 0.00 | 0.07 |
| Sudden | Monitor-risk | 0.81 | 0.21 | 0.62 | 0.00 | 0.00 | 1.04 |
| Sudden | Hierarchy | 0.81 | 0.21 | 0.61 | 0.00 | 0.00 | 1.04 |
| Sudden | Corrected | 0.78 | 0.18 | 0.56 | 0.00 | 0.00 | 0.97 |
| Sudden | Calibrated | 0.65 | 0.01 | 0.48 | 0.00 | 0.00 | 0.76 |
| Sudden | Evidence | 0.63 | -0.02 | 0.45 | 0.00 | 0.00 | 0.76 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Gradual | Greedy | -0.54 | -1.57 | -0.92 | 100.00 | 6.11 | 0.00 |
| Gradual | Standard | -0.07 | -1.26 | -0.43 | 64.44 | 9.10 | 0.21 |
| Gradual | Risk | 0.94 | 0.84 | 0.83 | 0.00 | 0.00 | 5.42 |
| Gradual | Adaptive | -0.15 | -1.14 | -0.46 | 78.89 | 0.00 | 0.07 |
| Gradual | Monitor-hold | 0.70 | 0.06 | 0.62 | 0.00 | 0.00 | 0.07 |
| Gradual | Monitor-risk | 1.06 | 0.55 | 0.92 | 0.00 | 0.00 | 0.76 |
| Gradual | Hierarchy | 1.06 | 0.55 | 0.92 | 0.00 | 0.00 | 0.76 |
| Gradual | Corrected | 1.03 | 0.51 | 0.88 | 0.00 | 0.00 | 0.69 |
| Gradual | Calibrated | 0.98 | 0.45 | 0.82 | 0.00 | 0.00 | 0.69 |
| Gradual | Evidence | 0.94 | 0.39 | 0.78 | 0.00 | 0.00 | 0.62 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Temporary | Greedy | 1.25 | -2.62 | 0.97 | 0.00 | 15.14 | 0.00 |
| Temporary | Standard | 2.01 | -2.47 | 1.74 | 0.00 | 23.96 | 0.35 |
| Temporary | Risk | 1.11 | 0.73 | 1.04 | 0.00 | 0.00 | 9.93 |
| Temporary | Adaptive | 1.56 | -2.15 | 1.39 | 0.00 | 0.00 | 0.07 |
| Temporary | Monitor-hold | 1.18 | -0.80 | 0.89 | 0.00 | 0.00 | 0.07 |
| Temporary | Monitor-risk | 1.34 | -0.45 | 1.12 | 0.00 | 0.00 | 2.99 |
| Temporary | Hierarchy | 1.34 | -0.44 | 1.12 | 0.00 | 0.00 | 2.99 |
| Temporary | Corrected | 1.35 | -0.50 | 1.12 | 0.00 | 0.00 | 2.92 |
| Temporary | Calibrated | 1.03 | -0.99 | 0.88 | 0.00 | 0.00 | 4.31 |
| Temporary | Evidence | 1.02 | -1.14 | 0.85 | 0.00 | 0.00 | 4.17 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Local | Greedy | 1.57 | 1.25 | 1.18 | 0.00 | 10.21 | 0.00 |
| Local | Standard | 2.39 | 2.02 | 2.06 | 0.00 | 11.04 | 0.21 |
| Local | Risk | 1.15 | 1.12 | 1.05 | 0.00 | 0.00 | 9.93 |
| Local | Adaptive | 1.87 | 1.56 | 1.54 | 0.00 | 0.00 | 0.07 |
| Local | Monitor-hold | 1.15 | 0.67 | 0.67 | 0.00 | 0.00 | 0.07 |
| Local | Monitor-risk | 1.45 | 1.07 | 1.20 | 0.00 | 0.00 | 2.71 |
| Local | Hierarchy | 1.44 | 1.05 | 1.19 | 0.00 | 0.00 | 2.71 |
| Local | Corrected | 1.55 | 1.20 | 1.24 | 0.00 | 0.00 | 0.90 |
| Local | Calibrated | 1.56 | 1.22 | 1.29 | 0.00 | 0.00 | 1.46 |
| Local | Evidence | 1.63 | 1.31 | 1.30 | 0.00 | 0.00 | 0.42 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.33 | 2.26 | 2.16 | 0.00 | 4.72 | 0.00 |
| Flat | Standard | 2.66 | 2.37 | 2.53 | 0.00 | 8.54 | 0.21 |
| Flat | Risk | 0.10 | -0.29 | 0.06 | 0.00 | 0.00 | 3.12 |
| Flat | Adaptive | 2.21 | 2.02 | 1.94 | 0.00 | 0.00 | 0.07 |
| Flat | Monitor-hold | 0.63 | -0.02 | 0.54 | 0.00 | 0.00 | 0.07 |
| Flat | Monitor-risk | 0.45 | -0.26 | 0.37 | 0.00 | 0.00 | 0.07 |
| Flat | Hierarchy | 0.45 | -0.26 | 0.37 | 0.00 | 0.00 | 0.07 |
| Flat | Corrected | 0.47 | -0.24 | 0.37 | 0.00 | 0.00 | 0.07 |
| Flat | Calibrated | 0.57 | -0.10 | 0.46 | 0.00 | 0.00 | 0.07 |
| Flat | Evidence | 0.60 | -0.06 | 0.49 | 0.00 | 0.00 | 0.07 |
| Cluster | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Cluster | Greedy | 1.61 | 1.31 | 1.20 | 0.00 | 11.25 | 0.00 |
| Cluster | Standard | 2.43 | 2.07 | 2.02 | 0.00 | 11.32 | 0.21 |
| Cluster | Risk | 1.15 | 1.12 | 1.02 | 0.00 | 0.00 | 9.86 |
| Cluster | Adaptive | 1.90 | 1.61 | 1.56 | 0.00 | 0.00 | 0.07 |
| Cluster | Monitor-hold | 1.20 | 0.74 | 0.67 | 0.00 | 0.00 | 0.07 |
| Cluster | Monitor-risk | 1.48 | 1.11 | 1.21 | 0.00 | 0.00 | 2.64 |
| Cluster | Hierarchy | 1.60 | 1.26 | 1.22 | 0.00 | 0.00 | 2.64 |
| Cluster | Corrected | 1.84 | 1.59 | 1.40 | 0.00 | 0.00 | 1.11 |
| Cluster | Calibrated | 1.76 | 1.48 | 1.32 | 0.00 | 0.00 | 1.04 |
| Cluster | Evidence | 1.94 | 1.72 | 1.65 | 0.00 | 0.00 | 0.14 |
| Sparse | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sparse | Greedy | 2.19 | 2.07 | 1.87 | 0.00 | 15.69 | 0.00 |
| Sparse | Standard | 3.08 | 2.93 | 2.77 | 0.00 | 19.79 | 0.21 |
| Sparse | Risk | 1.21 | 1.20 | 1.11 | 0.00 | 0.00 | 11.81 |
| Sparse | Adaptive | 2.44 | 2.32 | 2.18 | 0.00 | 0.00 | 0.07 |
| Sparse | Monitor-hold | 2.19 | 2.06 | 1.80 | 0.00 | 0.00 | 0.07 |
| Sparse | Monitor-risk | 2.19 | 2.06 | 1.80 | 0.00 | 0.00 | 0.28 |
| Sparse | Hierarchy | 2.18 | 2.04 | 1.78 | 0.00 | 0.00 | 0.28 |
| Sparse | Corrected | 2.22 | 2.10 | 1.95 | 0.00 | 0.00 | 0.07 |
| Sparse | Calibrated | 2.22 | 2.10 | 1.93 | 0.00 | 0.00 | 0.14 |
| Sparse | Evidence | 2.23 | 2.11 | 1.95 | 0.00 | 0.00 | 0.07 |

### 10,000 products

Complete pairs thresholds were 0.0000, 4.3317, 4.8424.

Corrected thresholds were 0.0000, 3.3161, 4.7766.

| Case | Raw usable | Corrected usable | Raw MAE | Corrected MAE | Capped MAE |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stable | 21.40 | 25.53 | 21.05 | 21.37 | 20.92 |
| Surge | 20.39 | 25.50 | 22.36 | 22.30 | 22.28 |
| Sudden | 21.38 | 25.51 | 21.05 | 21.44 | 20.93 |
| Gradual | 21.40 | 25.51 | 21.06 | 21.44 | 20.92 |
| Temporary | 21.37 | 25.49 | 21.06 | 21.40 | 20.94 |
| Local | 21.39 | 25.51 | 21.03 | 21.39 | 20.92 |
| Flat | 21.92 | 25.50 | 20.66 | 21.69 | 20.31 |
| Cluster | 21.38 | 25.51 | 21.04 | 21.38 | 20.92 |
| Sparse | 21.37 | 25.50 | 21.04 | 21.37 | 20.92 |

| Case | Policy | Alarm | Miss | Reach | Spill |
| --- | --- | ---: | ---: | ---: | ---: |
| Stable | Hierarchy | 14.44 | — | — | 0.06 |
| Stable | Corrected | 2.22 | — | — | 0.00 |
| Stable | Calibrated | 0.00 | — | — | 0.00 |
| Stable | Evidence | 1.11 | — | — | 0.00 |
| Surge | Hierarchy | 37.78 | — | — | 0.21 |
| Surge | Corrected | 3.33 | — | — | 0.00 |
| Surge | Calibrated | 2.22 | — | — | 0.00 |
| Surge | Evidence | 4.44 | — | — | 0.00 |
| Sudden | Hierarchy | 100.00 | 0.00 | 83.58 | — |
| Sudden | Corrected | 100.00 | 0.00 | 83.58 | — |
| Sudden | Calibrated | 100.00 | 0.00 | 76.44 | — |
| Sudden | Evidence | 100.00 | 0.00 | 76.39 | — |
| Gradual | Hierarchy | 100.00 | 0.00 | 68.63 | — |
| Gradual | Corrected | 100.00 | 0.00 | 64.27 | — |
| Gradual | Calibrated | 100.00 | 0.00 | 61.39 | — |
| Gradual | Evidence | 100.00 | 0.00 | 58.97 | — |
| Temporary | Hierarchy | 100.00 | 0.00 | 70.16 | — |
| Temporary | Corrected | 100.00 | 0.00 | 69.90 | — |
| Temporary | Calibrated | 100.00 | 0.00 | 48.82 | — |
| Temporary | Evidence | 100.00 | 0.00 | 48.81 | — |
| Local | Hierarchy | 100.00 | 0.00 | 15.72 | 15.02 |
| Local | Corrected | 100.00 | 0.00 | 4.09 | 3.79 |
| Local | Calibrated | 100.00 | 0.00 | 4.02 | 3.78 |
| Local | Evidence | 100.00 | 0.00 | 4.09 | 3.79 |
| Flat | Hierarchy | 100.00 | 0.00 | 83.58 | — |
| Flat | Corrected | 100.00 | 0.00 | 83.50 | — |
| Flat | Calibrated | 100.00 | 0.00 | 76.58 | — |
| Flat | Evidence | 100.00 | 0.00 | 76.52 | — |
| Cluster | Hierarchy | 100.00 | 0.00 | 84.02 | 2.45 |
| Cluster | Corrected | 100.00 | 0.00 | 81.78 | 0.00 |
| Cluster | Calibrated | 100.00 | 0.00 | 81.22 | 0.00 |
| Cluster | Evidence | 100.00 | 0.00 | 81.78 | 0.00 |
| Sparse | Hierarchy | 92.22 | 8.89 | 1.22 | 1.11 |
| Sparse | Corrected | 55.56 | 44.44 | 0.14 | 0.09 |
| Sparse | Calibrated | 36.67 | 63.33 | 0.11 | 0.09 |
| Sparse | Evidence | 50.00 | 51.11 | 0.13 | 0.09 |

| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Stable | Greedy | 2.78 | 2.78 | 2.75 | 0.00 | 0.35 | 0.00 |
| Stable | Standard | 3.68 | 3.68 | 3.65 | 0.00 | 4.17 | 0.00 |
| Stable | Risk | 1.26 | 1.26 | 1.23 | 0.00 | 0.00 | 0.00 |
| Stable | Adaptive | 2.98 | 2.98 | 2.95 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-hold | 2.78 | 2.78 | 2.74 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-risk | 2.78 | 2.78 | 2.74 | 0.00 | 0.00 | 0.00 |
| Stable | Hierarchy | 2.77 | 2.77 | 2.74 | 0.00 | 0.00 | 0.00 |
| Stable | Corrected | 2.78 | 2.78 | 2.74 | 0.00 | 0.00 | 0.00 |
| Stable | Calibrated | 2.78 | 2.78 | 2.74 | 0.00 | 0.00 | 0.00 |
| Stable | Evidence | 2.78 | 2.78 | 2.74 | 0.00 | 0.00 | 0.00 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 75.00 |
| Surge | Greedy | 2.79 | 2.79 | 2.77 | 0.00 | 0.00 | 75.00 |
| Surge | Standard | 3.30 | 3.18 | 3.28 | 0.00 | 0.90 | 75.00 |
| Surge | Risk | 0.41 | 0.13 | 0.39 | 0.00 | 0.00 | 75.00 |
| Surge | Adaptive | 2.87 | 2.84 | 2.82 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-hold | 2.66 | 2.62 | 2.61 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-risk | 2.66 | 2.62 | 2.61 | 0.00 | 0.00 | 75.00 |
| Surge | Hierarchy | 2.65 | 2.62 | 2.60 | 0.00 | 0.00 | 75.00 |
| Surge | Corrected | 2.66 | 2.62 | 2.61 | 0.00 | 0.00 | 75.00 |
| Surge | Calibrated | 2.66 | 2.62 | 2.61 | 0.00 | 0.00 | 75.00 |
| Surge | Evidence | 2.66 | 2.62 | 2.61 | 0.00 | 0.00 | 75.00 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -1.49 | -2.92 | -1.65 | 100.00 | 0.00 | 0.00 |
| Sudden | Standard | -1.16 | -2.77 | -1.35 | 100.00 | 0.90 | 0.00 |
| Sudden | Risk | 0.85 | 0.71 | 0.80 | 0.00 | 0.00 | 0.00 |
| Sudden | Adaptive | -1.14 | -2.52 | -1.29 | 100.00 | 0.00 | 0.00 |
| Sudden | Monitor-hold | 0.38 | -0.41 | 0.36 | 0.00 | 0.00 | 0.00 |
| Sudden | Monitor-risk | 0.83 | 0.18 | 0.79 | 0.00 | 0.00 | 0.00 |
| Sudden | Hierarchy | 0.83 | 0.18 | 0.79 | 0.00 | 0.00 | 0.00 |
| Sudden | Corrected | 0.83 | 0.18 | 0.79 | 0.00 | 0.00 | 0.00 |
| Sudden | Calibrated | 0.63 | -0.08 | 0.59 | 0.00 | 0.00 | 0.00 |
| Sudden | Evidence | 0.63 | -0.08 | 0.59 | 0.00 | 0.00 | 0.00 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Gradual | Greedy | -0.62 | -1.75 | -0.75 | 100.00 | 0.00 | 0.00 |
| Gradual | Standard | -0.17 | -1.46 | -0.33 | 100.00 | 0.90 | 0.00 |
| Gradual | Risk | 0.94 | 0.83 | 0.90 | 0.00 | 0.00 | 0.00 |
| Gradual | Adaptive | -0.30 | -1.39 | -0.42 | 100.00 | 0.00 | 0.00 |
| Gradual | Monitor-hold | 0.75 | 0.07 | 0.72 | 0.00 | 0.00 | 0.00 |
| Gradual | Monitor-risk | 1.11 | 0.56 | 1.07 | 0.00 | 0.00 | 0.00 |
| Gradual | Hierarchy | 1.11 | 0.55 | 1.07 | 0.00 | 0.00 | 0.00 |
| Gradual | Corrected | 1.05 | 0.48 | 0.98 | 0.00 | 0.00 | 0.00 |
| Gradual | Calibrated | 1.02 | 0.43 | 0.97 | 0.00 | 0.00 | 0.00 |
| Gradual | Evidence | 0.95 | 0.34 | 0.87 | 0.00 | 0.00 | 0.00 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Temporary | Greedy | 1.35 | -2.92 | 1.30 | 0.00 | 0.28 | 0.00 |
| Temporary | Standard | 2.07 | -2.78 | 1.98 | 0.00 | 3.12 | 0.00 |
| Temporary | Risk | 1.12 | 0.71 | 1.10 | 0.00 | 0.00 | 0.00 |
| Temporary | Adaptive | 1.61 | -2.52 | 1.54 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-hold | 1.32 | -0.83 | 1.29 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-risk | 1.45 | -0.48 | 1.42 | 0.00 | 0.00 | 0.00 |
| Temporary | Hierarchy | 1.45 | -0.48 | 1.42 | 0.00 | 0.00 | 0.00 |
| Temporary | Corrected | 1.45 | -0.49 | 1.42 | 0.00 | 0.00 | 0.00 |
| Temporary | Calibrated | 1.04 | -1.26 | 1.00 | 0.00 | 0.00 | 0.00 |
| Temporary | Evidence | 1.05 | -1.26 | 1.01 | 0.00 | 0.00 | 0.00 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Local | Greedy | 1.70 | 1.34 | 1.59 | 0.00 | 0.00 | 0.00 |
| Local | Standard | 2.46 | 2.05 | 2.34 | 0.00 | 0.90 | 0.00 |
| Local | Risk | 1.15 | 1.12 | 1.11 | 0.00 | 0.00 | 0.00 |
| Local | Adaptive | 1.94 | 1.59 | 1.83 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-hold | 1.72 | 1.37 | 1.62 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-risk | 1.73 | 1.38 | 1.62 | 0.00 | 0.00 | 0.00 |
| Local | Hierarchy | 1.57 | 1.17 | 1.44 | 0.00 | 0.00 | 0.00 |
| Local | Corrected | 1.69 | 1.33 | 1.59 | 0.00 | 0.00 | 0.00 |
| Local | Calibrated | 1.69 | 1.33 | 1.59 | 0.00 | 0.00 | 0.00 |
| Local | Evidence | 1.69 | 1.33 | 1.59 | 0.00 | 0.00 | 0.00 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.51 | 2.42 | 2.50 | 0.00 | 0.00 | 0.00 |
| Flat | Standard | 2.81 | 2.52 | 2.79 | 0.00 | 0.90 | 0.00 |
| Flat | Risk | 0.10 | -0.28 | 0.09 | 0.00 | 0.00 | 0.00 |
| Flat | Adaptive | 2.45 | 2.27 | 2.42 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-hold | 0.68 | -0.02 | 0.67 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-risk | 0.51 | -0.25 | 0.49 | 0.00 | 0.00 | 0.00 |
| Flat | Hierarchy | 0.51 | -0.25 | 0.49 | 0.00 | 0.00 | 0.00 |
| Flat | Corrected | 0.51 | -0.25 | 0.49 | 0.00 | 0.00 | 0.00 |
| Flat | Calibrated | 0.66 | -0.05 | 0.64 | 0.00 | 0.00 | 0.00 |
| Flat | Evidence | 0.66 | -0.05 | 0.64 | 0.00 | 0.00 | 0.00 |
| Cluster | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Cluster | Greedy | 1.71 | 1.35 | 1.59 | 0.00 | 0.00 | 0.00 |
| Cluster | Standard | 2.47 | 2.06 | 2.32 | 0.00 | 0.90 | 0.00 |
| Cluster | Risk | 1.15 | 1.12 | 1.12 | 0.00 | 0.00 | 0.00 |
| Cluster | Adaptive | 1.95 | 1.61 | 1.84 | 0.00 | 0.00 | 0.00 |
| Cluster | Monitor-hold | 1.72 | 1.36 | 1.59 | 0.00 | 0.00 | 0.00 |
| Cluster | Monitor-risk | 1.74 | 1.39 | 1.61 | 0.00 | 0.00 | 0.00 |
| Cluster | Hierarchy | 2.12 | 1.90 | 2.00 | 0.00 | 0.00 | 0.00 |
| Cluster | Corrected | 2.13 | 1.92 | 2.08 | 0.00 | 0.00 | 0.00 |
| Cluster | Calibrated | 2.13 | 1.91 | 2.07 | 0.00 | 0.00 | 0.00 |
| Cluster | Evidence | 2.13 | 1.92 | 2.08 | 0.00 | 0.00 | 0.00 |
| Sparse | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sparse | Greedy | 2.35 | 2.21 | 2.29 | 0.00 | 0.00 | 0.00 |
| Sparse | Standard | 3.20 | 3.04 | 3.13 | 0.00 | 0.90 | 0.00 |
| Sparse | Risk | 1.22 | 1.20 | 1.18 | 0.00 | 0.00 | 0.00 |
| Sparse | Adaptive | 2.57 | 2.43 | 2.52 | 0.00 | 0.00 | 0.00 |
| Sparse | Monitor-hold | 2.37 | 2.23 | 2.31 | 0.00 | 0.00 | 0.00 |
| Sparse | Monitor-risk | 2.37 | 2.23 | 2.31 | 0.00 | 0.00 | 0.00 |
| Sparse | Hierarchy | 2.35 | 2.20 | 2.29 | 0.00 | 0.00 | 0.00 |
| Sparse | Corrected | 2.36 | 2.23 | 2.31 | 0.00 | 0.00 | 0.00 |
| Sparse | Calibrated | 2.36 | 2.23 | 2.31 | 0.00 | 0.00 | 0.00 |
| Sparse | Evidence | 2.36 | 2.23 | 2.31 | 0.00 | 0.00 | 0.00 |
