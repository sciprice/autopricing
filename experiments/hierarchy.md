# Hierarchical monitoring with partial observations

## Protocol fixed before scoring

Reuse the [weekly monitoring study](monitor.md) with fresh catalog seeds
12–14 at 100, 1,000 and 10,000 products. Retain 16 selling weeks starting
2025-06-23, 30 paths per catalog per case, the Accurate historical validation
design and all seven policies. Add an eighth policy using the Monitor-risk
catalog rule plus selective returns to original prices. Retain Stable, Surge,
Sudden, Gradual, Temporary, Flat and the scattered quarter-catalog change.
Add a change within one quarter of categories starting in week 5. Divide
consecutive standard/premium pairs into 4, 8 and 20 nearly equal categories
respectively. Also test a scattered 10% of products.

All three monitoring strategies see the same randomized weekly panel. Sample
30% of items in expectation, with a quarter week of exposure at each of
two prices ($1 above and below list). Lose 15% of sampled records. Cap each
arm at half the item's weekly stock, rounded up, reduced to one fifth on
25% of sampled items. Exclude pairs hitting either cap. Charge $1 per sampled
pair plus five cents per observed sale in both arms, including lost records.
Only monitored policies pay. Panel inventory is separate from selling stock.
These are illustrative constraints and costs.

Use the original two-week catalog rule on available observations. When it
does not override adaptive prices, pool four completed weeks by category and
item. Screen categories for loss of the forecast slope relationship and
items for discrepancies in either direction. Use a 5% per-week Bonferroni
screen split equally across the two families, plus minimum evidence and
effect thresholds. Treat these as heuristic screens under censoring.
Revert both members of affected price pairs together and restore capacity
feasibility if needed. Never change more than 20% of prices per week.

Compare net cumulative contribution relative to unchanged prices, downside,
loss frequencies, measurement cost, budget and capacity pressure. Report
targeted coverage, healthy-item disruption, missed changes and control
alarms. Freeze rules before scoring. Keep monitoring evidence separate from
the previous idealized panel results.

## Reproduce

From the repository root with uv and Python 3.14 on macOS or Linux, run

```sh
uv run --locked --script experiments/portfolio.py --hierarchy
```

The runner uses the existing experiment lock with NumPy 2.5.5 and OR-Tools
9.15.6755. It writes the tables to stdout and solve diagnostics to stderr.
No solver is required by the installed package or ordinary CI. Standard,
risk-aware and adaptive planning run once per catalog with a 30-second
limit per solve, one worker through 1,000 products and eight at 10,000.
All monitoring variants reuse those decisions. Historical validation still
uses the idealized 24-week design from [the adaptive study](adaptive.md).
Only the weekly monitoring observations are sparse and censored.

## Observation and fallback rules

Selling periods run from the week of 2025-06-23 through the week of 2025-10-06.
Use NumPy default_rng with [43, size, catalog seed, path] for shocks and [44,
size, catalog seed, path, case index] for panels. Paths run from 0 through
29 and case indices follow table order from zero. Within each case and path,
all strategies see the same sales environment. The five fixed strategies
need no additional tests. The three monitors each pay the same cost in their
own simulation. Charge both arms even if the counts subsequently go missing.

The weekly shocks and first seven cases follow the linked monitoring study.
Local permutes sensitivities among a random 25% of items. Cluster permutes
across the union of selected categories, and Sparse among a random 10% of
items. Assignments persist from week 5 onward. Affected means included in the
permutation, even if a product's slope happens to stay close to its forecast.
Category membership is synthetic. Demand is independent across products.
Stock, budgets and capacity reset weekly. Panel revenue, substitution and
the opportunity cost of using test inventory are outside this model.

The panel draws independent Poisson counts at one dollar below and above
list. Twice their difference divided by forecast units estimates fractional
response. Missing pairs are removed first. For the remainder discard the
entire pair if either count reaches the inventory cap. This can bias slope
estimates because low-price sales hit stock limits more often. We do not
impute zeros. The catalog rule needs eight usable pairs with nonconstant
forecast responses. An unavailable weekly signal cannot start or clear an
alarm and interrupts the calm streak. The original 0.40 trigger and 0.20
recovery settings are unchanged.

When the global rule allows adaptive pricing, use the previous two to four
completed weeks. Each response has working variance 2.4 divided by forecast
units plus squared forecast fractional response divided by 12. This allows
for Poisson variation up to 120% of forecast volume and uniform slope noise.
Use a one-sided normal cutoff at 0.025 divided by category count for a loss
of regression slope above 0.40 with at least 12 usable item-weeks. The item
test requires two observations and an absolute value above 0.20 for the
mean signed error, with a two-sided normal cutoff at
0.025 divided by item count. The screen uses a noise approximation. Repeated
looks, shared observations and censoring preclude a guaranteed false-alarm
rate. Both screens can act on the same pair.

A flagged item returns its entire standard/premium pair to original prices.
This preserves spacing, eligibility, stock and forecast markdown limits.
If removing an increase would overload fulfillment, also revert pairs in
descending order of excess units until forecast capacity fits. A global
alarm overrides selective decisions and follows Monitor-risk, including a
week at original prices when switching active plans. The simulator checks
transitions against the weekly change limit and validates forecast capacity.
Only completed observations can affect a decision.

## Reading the tables

All entries are percentages, with 90 paths per case across three catalogs.
Products in smaller catalogs share prefixes with larger ones. Paths reuse
plans. These simulated frequencies are descriptive, with no overall weighting
across cases.

- Usable divides retained pairs by all item-weeks. Missing and Censored are
  mutually exclusive shares of sampled pairs. Cost divides total panel spend
  by total unchanged contribution.
- Global, Group and Item are the percentages of paths with at least one
  catalog fallback, category flag or individual flag respectively during
  the 16 weeks. An alert anywhere on a path can be unrelated to the change.
  Under Stable and Surge these are false alerts. Group and item checks run
  only when global fallback is inactive. Cluster category coverage counts
  the share of affected products whose category was flagged at least once
  in weeks 6–16, weighted by category size across paths. It excludes global
  and individual alerts.
- Reach and Spill measure how often the final hierarchical price differed
  from the fixed adaptive recommendation among affected and unaffected
  item-weeks respectively. Count only items the adaptive plan would have
  repriced. Include global overrides, partner reversions and capacity repair.
  A dash means no eligible items. The window covers weeks 5–16, or 5–8
  for Temporary. A high Reach alongside high Spill indicates poor targeting.
- Net and P05 are the mean and fifth percentile of paired 16-week contribution
  changes relative to holding list prices. Window uses only the indicated
  weeks. All three measures include monitoring cost where applicable.
  Loss measures paths below holding. Budget and Rationing count weekly
  markdown overruns after fulfillment and weeks requiring allocation at
  capacity. Loss and budget comparisons tolerate one millionth of a cent.

## Findings

Use category flags as a research candidate for large, coherent groups.
At 10,000 products in Cluster, the hierarchy earned 2.10% over holding,
ahead of Monitor-risk at 1.69% and fixed adaptive at 1.90%. Standard CP-SAT
earned 2.42% but exceeded the markdown budget in 0.56% of weeks. The category
screen covered 99.11% of affected items at least once. The hierarchy changed
84.05% of affected adaptive moves during the window and 2.05% of unaffected
ones. Standard CP-SAT also led the Cluster case at the smaller sizes.

This separation disappeared when the affected quarter was scattered.
At 10,000 products Reach was 15.32% and Spill 14.69%. For the scattered
10% case, the corresponding rates were just 1.26% and 1.18%. Frequent
alerts alone do not establish useful targeting.

At 100 products, the inherited global fallback activated in 84.44% of
stable paths. About 21 items per week supplied usable pairs. Stable
contribution dropped from +3.19% for fixed adaptive to +2.08% for the
hierarchy. The problem persisted even though the category and individual
screens never fired on these stable paths. At 10,000 products, category
alerts appeared in 14.44% of stable paths and 46.67% of volume-surge paths.
Test minimum information requirements and calibration under censoring and
repeated looks before considering automatic interventions.

## Local evidence

Apple M4 Pro, macOS 27.2.1 and Python 3.14.6. Both runs proved all 27
planning optima each. The repeat at 6b2a804 below adds affected-category
coverage and restricts both sides of Reach and Spill to adaptive moves.
Use only these corrected diagnostics. All 216 full-horizon means matched
at displayed precision. For standard CP-SAT at 10,000, two budget rates
differed by 0.07 percentage point and one window mean by 0.01. Parallel
search can choose different tied plans. Runs overlapped, so no solver
speed comparison is made.

Checks cover 13 small planning cases, forecast ledgers, the monitor's
recovery and transition rules, missing evidence, category and item signals,
capacity repair and future perturbations. Each strategy uses the same paired
selling shocks. The simulated measurement cost assumptions have no external
validation. No real business outcomes were observed.

### 100 products

| Case | Usable | Missing | Censored | Cost | Global | Group | Item | Reach | Spill |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | 21.30 | 15.32 | 13.50 | 0.21 | 84.44 | 0.00 | 0.00 | — | 40.74 |
| Surge | 20.55 | 14.73 | 16.85 | 0.22 | 88.89 | 3.33 | 0.00 | — | 43.20 |
| Sudden | 21.48 | 14.74 | 13.58 | 0.21 | 100.00 | 0.00 | 0.00 | 84.47 | — |
| Gradual | 21.57 | 14.73 | 13.34 | 0.21 | 100.00 | 0.00 | 0.00 | 78.02 | — |
| Temporary | 21.47 | 14.98 | 13.32 | 0.21 | 98.89 | 1.11 | 1.11 | 70.43 | — |
| Local | 21.46 | 15.00 | 13.73 | 0.21 | 98.89 | 4.44 | 1.11 | 67.85 | 68.69 |
| Flat | 22.07 | 14.96 | 11.56 | 0.21 | 100.00 | 2.22 | 0.00 | 86.27 | — |
| Cluster | 21.32 | 15.12 | 13.48 | 0.20 | 97.78 | 10.00 | 2.22 | 65.01 | 62.37 |
| Sparse | 21.40 | 15.05 | 13.37 | 0.20 | 93.33 | 3.33 | 1.11 | 50.69 | 49.61 |

Cluster category coverage after onset was 10.11%.

| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Stable | Greedy | 2.94 | 2.94 | 1.93 | 0.00 | 19.44 | 19.24 |
| Stable | Standard | 3.79 | 3.80 | 2.91 | 0.00 | 34.24 | 33.26 |
| Stable | Risk | 0.94 | 0.94 | 0.65 | 0.00 | 0.00 | 39.31 |
| Stable | Adaptive | 3.19 | 3.20 | 2.27 | 0.00 | 0.00 | 23.47 |
| Stable | Monitor-hold | 2.06 | 1.90 | 0.91 | 0.00 | 0.00 | 21.67 |
| Stable | Monitor-risk | 2.08 | 1.90 | 1.16 | 0.00 | 0.00 | 26.32 |
| Stable | Hierarchy | 2.08 | 1.90 | 1.16 | 0.00 | 0.00 | 26.32 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 79.03 |
| Surge | Greedy | 2.73 | 2.67 | 1.77 | 0.00 | 5.97 | 80.35 |
| Surge | Standard | 3.23 | 3.06 | 2.34 | 0.00 | 11.60 | 83.96 |
| Surge | Risk | 0.30 | 0.10 | 0.12 | 0.00 | 0.00 | 85.28 |
| Surge | Adaptive | 2.87 | 2.78 | 1.70 | 0.00 | 0.00 | 81.81 |
| Surge | Monitor-hold | 1.79 | 1.53 | 0.65 | 0.00 | 0.00 | 81.60 |
| Surge | Monitor-risk | 1.65 | 1.33 | 0.54 | 0.00 | 0.00 | 81.74 |
| Surge | Hierarchy | 1.65 | 1.32 | 0.54 | 0.00 | 0.00 | 81.74 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Sudden | Greedy | -1.42 | -2.87 | -2.56 | 94.44 | 11.04 | 5.35 |
| Sudden | Standard | -1.14 | -2.77 | -2.65 | 88.89 | 9.58 | 8.96 |
| Sudden | Risk | 0.63 | 0.53 | 0.20 | 0.00 | 0.00 | 32.29 |
| Sudden | Adaptive | -0.99 | -2.37 | -2.56 | 85.56 | 0.00 | 6.81 |
| Sudden | Monitor-hold | 0.36 | -0.43 | 0.12 | 0.00 | 0.00 | 16.81 |
| Sudden | Monitor-risk | 0.70 | 0.01 | 0.23 | 0.00 | 0.00 | 26.67 |
| Sudden | Hierarchy | 0.70 | 0.01 | 0.23 | 0.00 | 0.00 | 26.67 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Gradual | Greedy | -0.51 | -1.66 | -1.44 | 78.89 | 12.15 | 5.69 |
| Gradual | Standard | -0.10 | -1.38 | -1.21 | 56.67 | 12.57 | 9.58 |
| Gradual | Risk | 0.70 | 0.63 | 0.33 | 0.00 | 0.00 | 33.75 |
| Gradual | Adaptive | -0.11 | -1.20 | -1.35 | 50.00 | 0.00 | 7.64 |
| Gradual | Monitor-hold | 0.63 | -0.03 | 0.12 | 1.11 | 0.00 | 15.69 |
| Gradual | Monitor-risk | 0.95 | 0.38 | 0.31 | 2.22 | 0.00 | 25.00 |
| Gradual | Hierarchy | 0.95 | 0.38 | 0.31 | 2.22 | 0.00 | 25.00 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Temporary | Greedy | 1.49 | -2.83 | 0.63 | 0.00 | 16.94 | 14.31 |
| Temporary | Standard | 2.15 | -2.73 | 1.41 | 0.00 | 26.32 | 25.42 |
| Temporary | Risk | 0.83 | 0.54 | 0.54 | 0.00 | 0.00 | 36.88 |
| Temporary | Adaptive | 1.81 | -2.34 | 1.24 | 0.00 | 0.00 | 17.64 |
| Temporary | Monitor-hold | 1.03 | -0.86 | 0.39 | 1.11 | 0.00 | 18.12 |
| Temporary | Monitor-risk | 1.16 | -0.54 | 0.57 | 0.00 | 0.00 | 27.36 |
| Temporary | Hierarchy | 1.16 | -0.54 | 0.57 | 0.00 | 0.00 | 27.36 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Local | Greedy | 1.88 | 1.53 | 0.35 | 0.00 | 17.71 | 8.12 |
| Local | Standard | 2.69 | 2.34 | 1.53 | 1.11 | 26.94 | 15.35 |
| Local | Risk | 0.88 | 0.86 | 0.52 | 0.00 | 0.00 | 37.64 |
| Local | Adaptive | 2.28 | 1.99 | 1.35 | 0.00 | 0.00 | 12.57 |
| Local | Monitor-hold | 1.00 | 0.51 | 0.25 | 0.00 | 0.00 | 15.00 |
| Local | Monitor-risk | 1.29 | 0.88 | 0.73 | 0.00 | 0.00 | 25.62 |
| Local | Hierarchy | 1.29 | 0.87 | 0.73 | 0.00 | 0.00 | 25.62 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Flat | Greedy | 2.50 | 2.37 | 1.63 | 0.00 | 4.93 | 16.18 |
| Flat | Standard | 2.81 | 2.51 | 1.94 | 0.00 | 8.54 | 19.79 |
| Flat | Risk | 0.01 | -0.29 | -0.08 | 38.89 | 0.00 | 21.11 |
| Flat | Adaptive | 2.53 | 2.32 | 1.36 | 0.00 | 0.00 | 17.64 |
| Flat | Monitor-hold | 0.64 | -0.02 | 0.20 | 0.00 | 0.00 | 17.22 |
| Flat | Monitor-risk | 0.45 | -0.28 | 0.02 | 4.44 | 0.00 | 17.43 |
| Flat | Hierarchy | 0.45 | -0.29 | 0.02 | 4.44 | 0.00 | 17.43 |
| Cluster | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Cluster | Greedy | 1.89 | 1.55 | 0.65 | 2.22 | 17.64 | 9.03 |
| Cluster | Standard | 2.68 | 2.33 | 1.63 | 0.00 | 25.83 | 15.21 |
| Cluster | Risk | 0.87 | 0.85 | 0.54 | 0.00 | 0.00 | 37.22 |
| Cluster | Adaptive | 2.25 | 1.95 | 1.19 | 0.00 | 0.00 | 11.94 |
| Cluster | Monitor-hold | 1.12 | 0.61 | 0.39 | 0.00 | 0.00 | 15.14 |
| Cluster | Monitor-risk | 1.34 | 0.90 | 0.80 | 0.00 | 0.00 | 24.51 |
| Cluster | Hierarchy | 1.35 | 0.90 | 0.80 | 0.00 | 0.00 | 24.72 |
| Sparse | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 14.86 |
| Sparse | Greedy | 2.56 | 2.44 | 1.36 | 0.00 | 18.68 | 13.06 |
| Sparse | Standard | 3.39 | 3.28 | 2.37 | 0.00 | 31.46 | 24.17 |
| Sparse | Risk | 0.92 | 0.92 | 0.64 | 0.00 | 0.00 | 39.10 |
| Sparse | Adaptive | 2.86 | 2.76 | 1.96 | 0.00 | 0.00 | 17.50 |
| Sparse | Monitor-hold | 1.65 | 1.33 | 0.58 | 0.00 | 0.00 | 17.01 |
| Sparse | Monitor-risk | 1.74 | 1.43 | 0.87 | 0.00 | 0.00 | 23.06 |
| Sparse | Hierarchy | 1.74 | 1.43 | 0.87 | 0.00 | 0.00 | 23.06 |

### 1,000 products

| Case | Usable | Missing | Censored | Cost | Global | Group | Item | Reach | Spill |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | 21.41 | 15.06 | 13.53 | 0.21 | 0.00 | 26.67 | 0.00 | — | 0.40 |
| Surge | 20.41 | 15.03 | 16.72 | 0.21 | 1.11 | 31.11 | 1.11 | — | 0.77 |
| Sudden | 21.54 | 14.94 | 13.50 | 0.21 | 100.00 | 6.67 | 1.11 | 83.44 | — |
| Gradual | 21.46 | 14.97 | 13.35 | 0.20 | 100.00 | 13.33 | 0.00 | 68.90 | — |
| Temporary | 21.45 | 14.94 | 13.57 | 0.21 | 100.00 | 7.78 | 0.00 | 68.55 | — |
| Local | 21.37 | 15.03 | 13.59 | 0.20 | 81.11 | 55.56 | 12.22 | 43.94 | 43.32 |
| Flat | 21.98 | 14.96 | 11.78 | 0.21 | 100.00 | 7.78 | 1.11 | 83.29 | — |
| Cluster | 21.40 | 14.92 | 13.60 | 0.20 | 72.22 | 83.33 | 14.44 | 71.71 | 37.27 |
| Sparse | 21.46 | 14.95 | 13.50 | 0.21 | 4.44 | 57.78 | 13.33 | 2.81 | 2.59 |

Cluster category coverage after onset was 77.19%.

| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Stable | Greedy | 2.77 | 2.77 | 2.54 | 0.00 | 20.28 | 0.00 |
| Stable | Standard | 3.66 | 3.66 | 3.45 | 0.00 | 25.21 | 0.00 |
| Stable | Risk | 1.20 | 1.20 | 1.15 | 0.00 | 0.00 | 12.29 |
| Stable | Adaptive | 2.98 | 2.98 | 2.73 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-hold | 2.77 | 2.77 | 2.53 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-risk | 2.77 | 2.77 | 2.53 | 0.00 | 0.00 | 0.00 |
| Stable | Hierarchy | 2.77 | 2.76 | 2.51 | 0.00 | 0.00 | 0.00 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 75.00 |
| Surge | Greedy | 2.74 | 2.73 | 2.63 | 0.00 | 5.28 | 75.00 |
| Surge | Standard | 3.28 | 3.15 | 3.15 | 0.00 | 6.67 | 75.00 |
| Surge | Risk | 0.38 | 0.10 | 0.35 | 0.00 | 0.00 | 77.92 |
| Surge | Adaptive | 2.84 | 2.79 | 2.61 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-hold | 2.62 | 2.57 | 2.40 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-risk | 2.62 | 2.57 | 2.40 | 0.00 | 0.00 | 75.00 |
| Surge | Hierarchy | 2.61 | 2.55 | 2.39 | 0.00 | 0.00 | 75.00 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -1.44 | -2.84 | -2.00 | 100.00 | 5.49 | 0.00 |
| Sudden | Standard | -1.23 | -2.87 | -1.81 | 100.00 | 6.67 | 0.00 |
| Sudden | Risk | 0.79 | 0.66 | 0.65 | 0.00 | 0.00 | 3.54 |
| Sudden | Adaptive | -1.26 | -2.67 | -1.98 | 100.00 | 0.00 | 0.00 |
| Sudden | Monitor-hold | 0.37 | -0.44 | 0.29 | 0.00 | 0.00 | 0.00 |
| Sudden | Monitor-risk | 0.77 | 0.11 | 0.64 | 0.00 | 0.00 | 0.42 |
| Sudden | Hierarchy | 0.77 | 0.11 | 0.64 | 0.00 | 0.00 | 0.42 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Gradual | Greedy | -0.57 | -1.69 | -1.01 | 96.67 | 6.60 | 0.00 |
| Gradual | Standard | -0.24 | -1.54 | -0.67 | 81.11 | 7.01 | 0.00 |
| Gradual | Risk | 0.88 | 0.78 | 0.76 | 0.00 | 0.00 | 4.86 |
| Gradual | Adaptive | -0.39 | -1.52 | -0.93 | 90.00 | 0.00 | 0.00 |
| Gradual | Monitor-hold | 0.73 | 0.04 | 0.64 | 0.00 | 0.00 | 0.00 |
| Gradual | Monitor-risk | 1.06 | 0.49 | 0.94 | 0.00 | 0.00 | 0.35 |
| Gradual | Hierarchy | 1.06 | 0.49 | 0.93 | 0.00 | 0.00 | 0.35 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Temporary | Greedy | 1.37 | -2.86 | 1.11 | 0.00 | 16.04 | 0.00 |
| Temporary | Standard | 2.03 | -2.88 | 1.84 | 0.00 | 20.42 | 0.00 |
| Temporary | Risk | 1.06 | 0.65 | 1.00 | 0.00 | 0.00 | 9.51 |
| Temporary | Adaptive | 1.56 | -2.69 | 1.39 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-hold | 1.20 | -0.92 | 0.72 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-risk | 1.35 | -0.61 | 1.09 | 0.00 | 0.00 | 3.19 |
| Temporary | Hierarchy | 1.35 | -0.61 | 1.09 | 0.00 | 0.00 | 3.19 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Local | Greedy | 1.70 | 1.34 | 1.33 | 0.00 | 10.69 | 0.00 |
| Local | Standard | 2.41 | 1.99 | 1.96 | 0.00 | 7.99 | 0.00 |
| Local | Risk | 1.10 | 1.06 | 0.99 | 0.00 | 0.00 | 8.68 |
| Local | Adaptive | 1.89 | 1.53 | 1.48 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-hold | 1.18 | 0.65 | 0.67 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-risk | 1.46 | 1.02 | 1.19 | 0.00 | 0.00 | 1.94 |
| Local | Hierarchy | 1.44 | 1.00 | 1.19 | 0.00 | 0.00 | 1.94 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.49 | 2.39 | 2.36 | 0.00 | 5.28 | 0.00 |
| Flat | Standard | 2.84 | 2.56 | 2.67 | 0.00 | 6.67 | 0.00 |
| Flat | Risk | 0.09 | -0.28 | 0.06 | 0.00 | 0.00 | 2.92 |
| Flat | Adaptive | 2.48 | 2.31 | 2.23 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-hold | 0.69 | -0.00 | 0.60 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-risk | 0.52 | -0.23 | 0.42 | 0.00 | 0.00 | 0.00 |
| Flat | Hierarchy | 0.52 | -0.24 | 0.42 | 0.00 | 0.00 | 0.00 |
| Cluster | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Cluster | Greedy | 1.71 | 1.36 | 1.32 | 0.00 | 12.57 | 0.00 |
| Cluster | Standard | 2.43 | 2.02 | 2.05 | 0.00 | 8.33 | 0.00 |
| Cluster | Risk | 1.11 | 1.07 | 1.02 | 0.00 | 0.00 | 8.75 |
| Cluster | Adaptive | 1.92 | 1.57 | 1.62 | 0.00 | 0.00 | 0.00 |
| Cluster | Monitor-hold | 1.26 | 0.76 | 0.66 | 0.00 | 0.00 | 0.00 |
| Cluster | Monitor-risk | 1.51 | 1.09 | 1.26 | 0.00 | 0.00 | 1.39 |
| Cluster | Hierarchy | 1.69 | 1.33 | 1.28 | 0.00 | 0.00 | 1.39 |
| Sparse | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sparse | Greedy | 2.35 | 2.21 | 2.05 | 0.00 | 15.90 | 0.00 |
| Sparse | Standard | 3.17 | 3.00 | 2.94 | 0.00 | 15.49 | 0.00 |
| Sparse | Risk | 1.16 | 1.15 | 1.08 | 0.00 | 0.00 | 10.28 |
| Sparse | Adaptive | 2.55 | 2.41 | 2.32 | 0.00 | 0.00 | 0.00 |
| Sparse | Monitor-hold | 2.32 | 2.17 | 1.99 | 0.00 | 0.00 | 0.00 |
| Sparse | Monitor-risk | 2.32 | 2.17 | 2.01 | 0.00 | 0.00 | 0.14 |
| Sparse | Hierarchy | 2.31 | 2.15 | 1.96 | 0.00 | 0.00 | 0.14 |

### 10,000 products

| Case | Usable | Missing | Censored | Cost | Global | Group | Item | Reach | Spill |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | 21.39 | 14.98 | 13.76 | 0.20 | 0.00 | 14.44 | 0.00 | — | 0.04 |
| Surge | 20.38 | 15.01 | 17.07 | 0.21 | 0.00 | 46.67 | 1.11 | — | 0.30 |
| Sudden | 21.35 | 15.00 | 13.81 | 0.20 | 100.00 | 10.00 | 0.00 | 83.74 | — |
| Gradual | 21.36 | 15.04 | 13.75 | 0.20 | 100.00 | 46.67 | 0.00 | 68.79 | — |
| Temporary | 21.35 | 15.01 | 13.78 | 0.20 | 100.00 | 14.44 | 0.00 | 70.26 | — |
| Local | 21.38 | 14.97 | 13.80 | 0.20 | 3.33 | 100.00 | 56.67 | 15.32 | 14.69 |
| Flat | 21.90 | 15.02 | 11.95 | 0.20 | 100.00 | 8.89 | 0.00 | 83.75 | — |
| Cluster | 21.37 | 15.05 | 13.75 | 0.20 | 4.44 | 100.00 | 60.00 | 84.05 | 2.05 |
| Sparse | 21.37 | 15.00 | 13.79 | 0.20 | 0.00 | 82.22 | 35.56 | 1.26 | 1.18 |

Cluster category coverage after onset was 99.11%.

| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Stable | Greedy | 2.75 | 2.74 | 2.73 | 0.00 | 0.21 | 0.00 |
| Stable | Standard | 3.65 | 3.65 | 3.61 | 0.00 | 2.50 | 0.00 |
| Stable | Risk | 1.25 | 1.25 | 1.23 | 0.00 | 0.00 | 0.00 |
| Stable | Adaptive | 2.96 | 2.96 | 2.92 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-hold | 2.76 | 2.76 | 2.72 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-risk | 2.76 | 2.76 | 2.72 | 0.00 | 0.00 | 0.00 |
| Stable | Hierarchy | 2.76 | 2.76 | 2.72 | 0.00 | 0.00 | 0.00 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 75.00 |
| Surge | Greedy | 2.79 | 2.81 | 2.77 | 0.00 | 0.07 | 75.00 |
| Surge | Standard | 3.30 | 3.19 | 3.25 | 0.00 | 0.56 | 75.00 |
| Surge | Risk | 0.41 | 0.13 | 0.39 | 0.00 | 0.00 | 75.00 |
| Surge | Adaptive | 2.90 | 2.87 | 2.84 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-hold | 2.68 | 2.66 | 2.63 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-risk | 2.68 | 2.66 | 2.63 | 0.00 | 0.00 | 75.00 |
| Surge | Hierarchy | 2.68 | 2.65 | 2.61 | 0.00 | 0.00 | 75.00 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -1.59 | -3.04 | -1.81 | 100.00 | 0.07 | 0.00 |
| Sudden | Standard | -1.27 | -2.91 | -1.44 | 100.00 | 0.56 | 0.00 |
| Sudden | Risk | 0.84 | 0.70 | 0.79 | 0.00 | 0.00 | 0.00 |
| Sudden | Adaptive | -1.29 | -2.71 | -1.41 | 100.00 | 0.00 | 0.00 |
| Sudden | Monitor-hold | 0.37 | -0.43 | 0.35 | 0.00 | 0.00 | 0.00 |
| Sudden | Monitor-risk | 0.81 | 0.16 | 0.76 | 0.00 | 0.00 | 0.00 |
| Sudden | Hierarchy | 0.81 | 0.16 | 0.76 | 0.00 | 0.00 | 0.00 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Gradual | Greedy | -0.71 | -1.86 | -0.88 | 100.00 | 0.07 | 0.00 |
| Gradual | Standard | -0.27 | -1.58 | -0.41 | 100.00 | 0.56 | 0.00 |
| Gradual | Risk | 0.93 | 0.82 | 0.89 | 0.00 | 0.00 | 0.00 |
| Gradual | Adaptive | -0.42 | -1.55 | -0.52 | 100.00 | 0.00 | 0.00 |
| Gradual | Monitor-hold | 0.73 | 0.05 | 0.71 | 0.00 | 0.00 | 0.00 |
| Gradual | Monitor-risk | 1.09 | 0.53 | 1.04 | 0.00 | 0.00 | 0.00 |
| Gradual | Hierarchy | 1.09 | 0.53 | 1.04 | 0.00 | 0.00 | 0.00 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Temporary | Greedy | 1.30 | -3.04 | 1.22 | 0.00 | 0.21 | 0.00 |
| Temporary | Standard | 2.01 | -2.91 | 1.95 | 0.00 | 1.81 | 0.00 |
| Temporary | Risk | 1.11 | 0.70 | 1.09 | 0.00 | 0.00 | 0.00 |
| Temporary | Adaptive | 1.54 | -2.71 | 1.49 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-hold | 1.29 | -0.88 | 1.27 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-risk | 1.43 | -0.53 | 1.40 | 0.00 | 0.00 | 0.00 |
| Temporary | Hierarchy | 1.43 | -0.53 | 1.39 | 0.00 | 0.00 | 0.00 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Local | Greedy | 1.67 | 1.31 | 1.56 | 0.00 | 0.07 | 0.00 |
| Local | Standard | 2.43 | 2.02 | 2.32 | 0.00 | 0.56 | 0.00 |
| Local | Risk | 1.15 | 1.12 | 1.11 | 0.00 | 0.00 | 0.00 |
| Local | Adaptive | 1.91 | 1.56 | 1.79 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-hold | 1.70 | 1.34 | 1.57 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-risk | 1.70 | 1.35 | 1.57 | 0.00 | 0.00 | 0.00 |
| Local | Hierarchy | 1.55 | 1.14 | 1.44 | 0.00 | 0.00 | 0.00 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.52 | 2.45 | 2.49 | 0.00 | 0.07 | 0.00 |
| Flat | Standard | 2.82 | 2.55 | 2.77 | 0.00 | 0.56 | 0.00 |
| Flat | Risk | 0.10 | -0.28 | 0.10 | 0.00 | 0.00 | 0.00 |
| Flat | Adaptive | 2.49 | 2.33 | 2.44 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-hold | 0.68 | -0.01 | 0.67 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-risk | 0.51 | -0.24 | 0.49 | 0.00 | 0.00 | 0.00 |
| Flat | Hierarchy | 0.51 | -0.24 | 0.49 | 0.00 | 0.00 | 0.00 |
| Cluster | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Cluster | Greedy | 1.67 | 1.31 | 1.57 | 0.00 | 0.07 | 0.00 |
| Cluster | Standard | 2.42 | 2.02 | 2.30 | 0.00 | 0.56 | 0.00 |
| Cluster | Risk | 1.15 | 1.11 | 1.11 | 0.00 | 0.00 | 0.00 |
| Cluster | Adaptive | 1.90 | 1.55 | 1.79 | 0.00 | 0.00 | 0.00 |
| Cluster | Monitor-hold | 1.68 | 1.32 | 1.55 | 0.00 | 0.00 | 0.00 |
| Cluster | Monitor-risk | 1.69 | 1.33 | 1.55 | 0.00 | 0.00 | 0.00 |
| Cluster | Hierarchy | 2.10 | 1.88 | 2.02 | 0.00 | 0.00 | 0.00 |
| Sparse | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sparse | Greedy | 2.32 | 2.17 | 2.24 | 0.00 | 0.07 | 0.00 |
| Sparse | Standard | 3.16 | 3.00 | 3.07 | 0.00 | 0.62 | 0.00 |
| Sparse | Risk | 1.21 | 1.19 | 1.18 | 0.00 | 0.00 | 0.00 |
| Sparse | Adaptive | 2.54 | 2.40 | 2.46 | 0.00 | 0.00 | 0.00 |
| Sparse | Monitor-hold | 2.34 | 2.20 | 2.26 | 0.00 | 0.00 | 0.00 |
| Sparse | Monitor-risk | 2.34 | 2.20 | 2.26 | 0.00 | 0.00 | 0.00 |
| Sparse | Hierarchy | 2.32 | 2.17 | 2.23 | 0.00 | 0.00 | 0.00 |
