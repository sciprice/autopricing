# Does historical price response help select a pricing policy?

## Protocol fixed before scoring

Use fresh [weekly catalogs](scale.md) with seeds 6, 7 and 8 at 100, 1,000
and 10,000 products. Reuse unchanged, greedy, standard CP-SAT and [risk-aware
CP-SAT](risk.md). Give the fifth policy independent historical evidence for
each forecast. Keep stock, margin, price spacing, change limits and fulfillment
capacity identical. Use the conservative 80% markdown cap for adaptive plans.
Use the same 30-second solve limit and one worker through 1,000 products,
eight at 10,000. Do not tune decisions on simulated outcomes.

The fixed forecasts precede 24 validation weeks starting 2025-01-06 through
2025-06-16. Observe independent uncensored Poisson demand at randomly ordered
prices $1 below and above current, twelve weeks each. Keep 10% of items at
current price throughout as a no-variation control. Estimate units lost per
dollar as half the difference in mean units between low and high prices.
Compare with the forecast slope, dividing absolute disagreement by forecast
units at current price. High confidence means disagreement at most 0.06,
moderate at most 0.14, otherwise low. Always classify constant prices as low.
These illustrative thresholds measure agreement, not calibrated probabilities.

Solve one joint model. High-confidence items use the nominal gain in
contribution, moderate items use the nine-case conservative floor and low
items hold price. Keep only positive moves or unchanged prices. Express both
scores in twentieths of a cent. Recheck all decisions against business rules.

Test accurate, persistently shuffled, flat and mixed response histories.
The mixed population uses equal halves of accurate and unreliable responses,
splitting the latter equally between shuffled and flat in expectation.
Simulate the week starting 2025-06-23 using those responses, plus a sudden
shuffle after accurate history. Apply 100 paired independent level and slope
noise draws per catalog as in [the uncertainty study](uncertainty.md).
Measure mean contribution versus holding, fifth percentile, loss frequencies,
budget and capacity pressure. Examine confidence coverage and verify small
optima. Use a separate random stream for evaluation after freezing plans.

## Reproduction

Run with Python 3.14 and uv on Linux or macOS.

```sh
uv run --locked --script experiments/portfolio.py --adaptive
```

The runner uses the existing script lock with OR-Tools 9.15.6755 and NumPy
2.5.5. It prints tables on stdout and solve status, relative gap and seconds
on stderr. The isolated runner sits outside the installed package and CI.
For each catalog, NumPy default_rng uses [39, size, seed] for history and
[40, size, seed] for evaluation. The planner receives the forecast catalog,
the historical price moves and observed counts. Hidden responses are inputs
only to the data generator and scorer.

- **Accurate** means the forecast price slopes match the underlying slopes
  before weekly noise. **Shuffled** permutes slopes divided by forecast units,
  then multiplies by the receiving product's units. The mismatch persists
  from validation into evaluation. **Flat** has no response to price. **Mixed**
  combines all three within a catalog.
- **Sudden** draws a fresh permutation after validation. It reuses the exact
  prices chosen from Accurate history. **No warning** is a matched control
  added after the initial run. It applies those same decisions to the exact
  Shuffled future. The runner checks that all four nonadaptive policies give
  identical outcomes under Shuffled and No warning.
- Each evaluation draw multiplies forecast levels by independent uniform
  factors from 0.8 to 1.2 and hidden slopes by factors from 0.5 to 1.5.
  All policies face the same factors. The [scoring rules](uncertainty.md)
  cap sales at stock and ration proportionally at shared capacity. Markdown
  overruns use shipped units and remain in the sample.

The runner checks exact tier boundaries, constant prices, three small adaptive
optima by enumeration, ten prior optimization cases, hand-calculated sales
and exact recovery of all five forecast ledgers. The changed-price share
counts selected moves across all items. Two-dollar moves extrapolate beyond
the validation price offsets. Historical observations assume randomized prices
and complete exposure. Performance on confounded or censored sales is unknown.

## How to interpret the comparison

In mixed catalogs, adaptive pricing had the highest mean contribution at
1,000 and 10,000 products. Standard CP-SAT led at 100. Standard also led at
every size when the forecasts were accurate or demand was flat. Flat demand
rewards increases mechanically. The conservative policy only cuts prices in
this setup, explaining its losses in that case.

When price sensitivities were persistently misassigned, the adaptive rule
changed fewer prices. It changed 7.00% of items
at 10,000 products versus 18.86% with accurate history. In contrast, a sudden
change after validation caused adaptive pricing to underperform holding in
every draw at 1,000 and 10,000 products. The risk-aware policy had the highest
mean contribution after that change at all sizes. A stable backtest cannot
rule out a future break.

These comparisons bundle historical evidence, move eligibility and budget
reserves. They cannot attribute the whole advantage to confidence scoring.
The policy gets additional validation observations that the baselines ignore.
The rule tests agreement and does not measure statistical precision. It may
reward noisy agreement and reject informative disagreement. Check gradual
drift and the cost of detecting a change before using it for real decisions.

## Reading the tables

All entries are percentages. Coverage is the mean share across three catalogs
of each size. Mean and P05 are the arithmetic mean and fifth percentile of
paired weekly contribution changes relative to unchanged prices. Loss is the
frequency of falling below unchanged. Budget and Rationing are frequencies
of exceeding the original markdown allowance and hitting the fulfillment
limit with excess orders. Loss and budget comparisons allow one millionth
of a cent for numerical noise. Each row uses 300 draws conditional on only
three histories. Catalog sizes share prefixes and draws reuse plans. These
are simulated outcomes with no assigned probability across cases, so there
is no overall weighted winner or evidence of realized profit.

## Local evidence

On Apple M4 Pro, macOS 27.2.1 and Python 3.14.6, both runs proved all 54
planning optima per run. The repeat at b8b02b0 reproduced every original
entry at displayed precision and added No warning. For the identical
10,000-product future, adaptive contribution went from +1.26% with advance
evidence to −2.67% without it. The other four policies were unchanged.
No adaptive markdown budget overrun occurred in the tested draws. This
does not guarantee future budget compliance.

### 100 products

| History | Low | Moderate | High | Changed |
| --- | ---: | ---: | ---: | ---: |
| Accurate | 10.33 | 12.33 | 77.33 | 18.67 |
| Shuffled | 58.67 | 22.00 | 19.33 | 6.00 |
| Flat | 79.67 | 13.67 | 6.67 | 6.67 |
| Mixed | 34.33 | 21.67 | 44.00 | 14.67 |

| Case | Policy | Mean | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Accurate | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 12.33 |
| Accurate | Greedy | 2.44 | 1.70 | 0.00 | 38.33 | 9.00 |
| Accurate | Standard | 3.15 | 2.30 | 0.00 | 33.33 | 15.00 |
| Accurate | Risk | 0.83 | 0.06 | 3.33 | 0.00 | 40.67 |
| Accurate | Adaptive | 2.63 | 1.92 | 0.00 | 0.00 | 12.33 |
| Shuffled | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 12.33 |
| Shuffled | Greedy | -3.93 | -6.11 | 99.67 | 27.67 | 0.00 |
| Shuffled | Standard | -4.47 | -6.43 | 100.00 | 0.00 | 0.00 |
| Shuffled | Risk | 0.40 | -0.17 | 23.00 | 0.00 | 28.33 |
| Shuffled | Adaptive | 0.74 | 0.12 | 3.00 | 0.00 | 27.33 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 12.33 |
| Flat | Greedy | 2.37 | 1.84 | 0.00 | 0.00 | 12.33 |
| Flat | Standard | 2.54 | 1.77 | 0.00 | 0.00 | 12.33 |
| Flat | Risk | -0.30 | -0.36 | 100.00 | 0.00 | 12.33 |
| Flat | Adaptive | 1.13 | 0.49 | 0.00 | 0.00 | 12.33 |
| Mixed | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 12.33 |
| Mixed | Greedy | 2.16 | 0.57 | 0.33 | 30.00 | 9.00 |
| Mixed | Standard | 2.60 | 1.21 | 0.00 | 15.00 | 8.00 |
| Mixed | Risk | 0.64 | -0.05 | 9.33 | 0.00 | 31.00 |
| Mixed | Adaptive | 2.30 | 1.31 | 0.00 | 0.00 | 24.00 |
| No warning | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 12.33 |
| No warning | Greedy | -3.93 | -6.11 | 99.67 | 27.67 | 0.00 |
| No warning | Standard | -4.47 | -6.43 | 100.00 | 0.00 | 0.00 |
| No warning | Risk | 0.40 | -0.17 | 23.00 | 0.00 | 28.33 |
| No warning | Adaptive | -4.05 | -6.65 | 99.67 | 0.00 | 0.00 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 12.33 |
| Sudden | Greedy | -3.01 | -4.93 | 99.00 | 38.00 | 0.00 |
| Sudden | Standard | -3.21 | -5.52 | 99.67 | 3.00 | 0.00 |
| Sudden | Risk | 0.51 | -0.13 | 12.00 | 0.00 | 30.00 |
| Sudden | Adaptive | -3.47 | -5.48 | 99.67 | 0.00 | 0.00 |

### 1,000 products

| History | Low | Moderate | High | Changed |
| --- | ---: | ---: | ---: | ---: |
| Accurate | 10.33 | 12.40 | 77.27 | 18.70 |
| Shuffled | 56.33 | 23.07 | 20.60 | 6.90 |
| Flat | 78.43 | 13.50 | 8.07 | 7.57 |
| Mixed | 38.13 | 15.07 | 46.80 | 14.17 |

| Case | Policy | Mean | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Accurate | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Accurate | Greedy | 2.76 | 2.49 | 0.00 | 24.33 | 0.00 |
| Accurate | Standard | 3.51 | 3.28 | 0.00 | 23.67 | 0.33 |
| Accurate | Risk | 1.17 | 1.00 | 0.00 | 0.00 | 9.00 |
| Accurate | Adaptive | 2.86 | 2.65 | 0.00 | 0.00 | 0.33 |
| Shuffled | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Shuffled | Greedy | -2.79 | -3.18 | 100.00 | 0.00 | 0.00 |
| Shuffled | Standard | -2.80 | -3.42 | 100.00 | 0.00 | 0.00 |
| Shuffled | Risk | 0.66 | 0.49 | 0.00 | 0.00 | 1.67 |
| Shuffled | Adaptive | 1.22 | 1.05 | 0.00 | 0.00 | 5.67 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.34 | 2.24 | 0.00 | 0.00 | 0.00 |
| Flat | Standard | 2.47 | 2.36 | 0.00 | 0.00 | 0.00 |
| Flat | Risk | -0.29 | -0.30 | 100.00 | 0.00 | 0.00 |
| Flat | Adaptive | 1.32 | 1.27 | 0.00 | 0.00 | 0.00 |
| Mixed | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Mixed | Greedy | 1.40 | 1.00 | 0.00 | 0.00 | 0.00 |
| Mixed | Standard | 1.90 | 1.64 | 0.00 | 0.00 | 0.00 |
| Mixed | Risk | 0.73 | 0.54 | 0.00 | 0.00 | 2.00 |
| Mixed | Adaptive | 2.45 | 2.25 | 0.00 | 0.00 | 1.33 |
| No warning | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| No warning | Greedy | -2.79 | -3.18 | 100.00 | 0.00 | 0.00 |
| No warning | Standard | -2.80 | -3.42 | 100.00 | 0.00 | 0.00 |
| No warning | Risk | 0.66 | 0.49 | 0.00 | 0.00 | 1.67 |
| No warning | Adaptive | -2.39 | -3.07 | 100.00 | 0.00 | 0.00 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -2.92 | -3.53 | 100.00 | 0.00 | 0.00 |
| Sudden | Standard | -2.78 | -3.16 | 100.00 | 0.00 | 0.00 |
| Sudden | Risk | 0.77 | 0.55 | 0.00 | 0.00 | 2.33 |
| Sudden | Adaptive | -2.64 | -3.09 | 100.00 | 0.00 | 0.00 |

### 10,000 products

| History | Low | Moderate | High | Changed |
| --- | ---: | ---: | ---: | ---: |
| Accurate | 10.27 | 12.09 | 77.63 | 18.86 |
| Shuffled | 56.05 | 23.66 | 20.29 | 7.00 |
| Flat | 78.19 | 13.74 | 8.07 | 7.73 |
| Mixed | 38.52 | 15.37 | 46.11 | 14.09 |

| Case | Policy | Mean | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Accurate | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Accurate | Greedy | 2.74 | 2.63 | 0.00 | 0.33 | 0.00 |
| Accurate | Standard | 3.64 | 3.54 | 0.00 | 2.67 | 0.00 |
| Accurate | Risk | 1.25 | 1.20 | 0.00 | 0.00 | 0.00 |
| Accurate | Adaptive | 2.95 | 2.87 | 0.00 | 0.00 | 0.00 |
| Shuffled | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Shuffled | Greedy | -3.06 | -3.23 | 100.00 | 0.00 | 0.00 |
| Shuffled | Standard | -2.89 | -3.08 | 100.00 | 0.00 | 0.00 |
| Shuffled | Risk | 0.68 | 0.63 | 0.00 | 0.00 | 0.00 |
| Shuffled | Adaptive | 1.26 | 1.21 | 0.00 | 0.00 | 0.00 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.42 | 2.36 | 0.00 | 0.00 | 0.00 |
| Flat | Standard | 2.53 | 2.45 | 0.00 | 0.00 | 0.00 |
| Flat | Risk | -0.28 | -0.28 | 100.00 | 0.00 | 0.00 |
| Flat | Adaptive | 1.33 | 1.24 | 0.00 | 0.00 | 0.00 |
| Mixed | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Mixed | Greedy | 1.20 | 1.03 | 0.00 | 0.00 | 0.00 |
| Mixed | Standard | 1.72 | 1.58 | 0.00 | 0.00 | 0.00 |
| Mixed | Risk | 0.75 | 0.69 | 0.00 | 0.00 | 0.00 |
| Mixed | Adaptive | 2.49 | 2.42 | 0.00 | 0.00 | 0.00 |
| No warning | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| No warning | Greedy | -3.06 | -3.23 | 100.00 | 0.00 | 0.00 |
| No warning | Standard | -2.89 | -3.08 | 100.00 | 0.00 | 0.00 |
| No warning | Risk | 0.68 | 0.63 | 0.00 | 0.00 | 0.00 |
| No warning | Adaptive | -2.67 | -2.79 | 100.00 | 0.00 | 0.00 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -3.04 | -3.21 | 100.00 | 0.00 | 0.00 |
| Sudden | Standard | -2.94 | -3.12 | 100.00 | 0.00 | 0.00 |
| Sudden | Risk | 0.71 | 0.63 | 0.00 | 0.00 | 0.00 |
| Sudden | Adaptive | -2.71 | -2.93 | 100.00 | 0.00 | 0.00 |
