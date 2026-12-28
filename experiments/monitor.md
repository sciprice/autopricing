# Monitoring price response over time

## Protocol fixed before scoring

Use fresh catalog seeds 9, 10 and 11 at 100, 1,000 and 10,000 items.
Reuse the [adaptive experiment](adaptive.md) and its 24-week Accurate validation
history. Freeze unchanged, greedy, standard CP-SAT, risk-aware CP-SAT and
adaptive plans before week 1. Follow each for 16 independent weekly selling
periods starting 2025-06-23. Reset stock, capacity and budgets weekly. Use
30 paired paths per catalog per case. Do not fit or tune on the evaluation paths.

Compare the five fixed plans with two monitored versions of adaptive pricing.
Give every strategy the same observations. Only monitored versions use the
weekly signal. Simulate a separate randomized measurement panel for each item
at ±$1 with half a week's exposure per price, uncensored independent Poisson
counts. Estimate response as low-price count less high-price count divided
by forecast units. Regress these fractional responses on forecast fractional
responses with an intercept across products. Signal loss is one minus the
slope coefficient. Use the average of the last two completed weeks. Enter
fallback above 0.40 and recover after two consecutive averages below 0.20.
No intervention before two weeks of evidence. Thresholds are illustrative.

One version holds original prices during alarms. The other targets the
risk-aware plan. Route switches between two distinct active plans through
one week of original prices to respect the 20% weekly change limit. Compare
all prices and markdowns with the original list. Check transitions.

Starting in week 5, test sudden reassignment of fractional sensitivities,
a six-week linear transition to reassignment, a temporary reassignment for
weeks 5–8, reassignment within a random quarter of products, and a flat
response. Include a stable control and a 20% volume increase without a slope
change. Apply the same weekly independent level and slope noise as before.
Compare cumulative contribution against holding, downside, budget breaches,
rationing, false alarms, missed changes and time to action. Report failures.

## Reproduce

Run from the repository root using Python 3.14 and uv on macOS or Linux.

```sh
uv run --locked --script experiments/portfolio.py --monitor
```

The script reuses the experiment lock with OR-Tools 9.15.6755 and NumPy 2.5.5.
It prints the tables below on stdout and solver diagnostics on stderr. The
runner is separate from the installed package and hosted checks. The three
CP-SAT objectives per catalog are standard, risk-aware and adaptive. The
monitored policies switch between frozen plans and do not refit or solve
again. Use one worker through 1,000 items, eight at 10,000, solver seed 42
and 30 seconds per solve. See the linked studies for the weekly constraints
and the historical confidence rule.

## What the detector can see

Weekly independent uniform multipliers of 0.8–1.2 on forecast units and
0.5–1.5 on underlying slopes affect both panel counts and selling demand.
Generate a new permutation per path and keep it for the drift episode.
Gradual drift mixes the original and permuted fractional responses in
six equal steps, reaching the full change in week 10. Local changes only
permute within the chosen quarter. Flat sets the slope to zero. Surge
multiplies the noisy base level by 1.2 without changing slopes. NumPy
default_rng uses [41, size, catalog seed, path] with paths 0–29 for demand,
and [42, size, catalog seed, path, case index] for panel draws, indexing
cases from zero in table order. All policies face the same economic shocks
and have access to the same panel in a given case.

For each price, draw a count with mean half of nonnegative weekly demand.
The count difference already accounts for both the $2 price separation and
half exposure. A regression coefficient near one indicates that product
sensitivities still line up with forecasts. A value near zero signals loss
of that relationship. The detector can miss a change affecting only a
subset of items. It does not monitor a common shift in sales volume.

The panel is a strong assumption. It supplies additional randomized,
uncensored observations for every item every week at no simulated cost.
It is separate from selling inventory. Real exposure, execution costs and
sparse or censored sales could materially change these results. No temporal
carryover, replenishment delay or substitution is modeled. The comparison
measures synthetic contribution, with no evidence of realized profit.

## Reading the tables

Results pool 90 paths per case across just three histories at each size.
Sizes share catalog prefixes. These are descriptive frequencies. All entries
except lag are percentages.

- Early means any alarm active through week 5, before evidence of the change
  could affect a decision. Any counts paths with an alarm at any point.
  In Stable and Surge, Any is the path-level false alarm rate. Fallback
  counts alarm weeks as a share of all 16 weeks across paths.
- Miss means no active alarm from week 6 through the end of the drift window.
  Lag is mean weeks from onset to first active fallback in that interval,
  conditional on a hit. An early alarm still active in week 6 counts as one
  week. Risk used counts paths actually reaching risk-aware prices in the
  window, including the effect of the required transition week.
- Mean and P05 are the mean and fifth percentile of paired cumulative
  contribution changes relative to holding over all 16 weeks. Window is
  the mean relative change for weeks 5–16 alone, or 5–8 for Temporary.
  Loss counts paths below holding over the full horizon. Budget and
  Rationing are weekly frequencies of markdown overruns after shipment
  and proportional allocation at capacity. Comparisons allow one millionth
  of a cent for numerical noise.

## Findings and limits

At 10,000 items, Monitor-risk improved mean 16-week contribution from
−1.21% for fixed adaptive pricing to +1.01% during the sudden-shift study.
It also led under gradual reassignment. Monitor-hold reduced the damage
but gave up the benefit of selective markdowns during a lasting change.
The detector must observe at least one changed week before reacting, and
switching to risk-aware prices requires one further week at original prices.

Two failures matter for the next experiment.

- A quarter-catalog change missed the 0.40 threshold in all paths at
  1,000 and 10,000 items. If the affected fraction is representative, the
  expected loss in the catalog-wide coefficient is only about 0.25. Less
  sampling noise at larger sizes makes crossing this threshold unlikely.
  Test monitoring by product group with false-alarm controls.
- Flat demand also erases the association with the forecast. In that case
  prices can rise without losing volume, and falling back to markdowns
  sacrifices contribution. At 10,000 products fixed adaptive gained 2.46%
  versus 0.71% with Monitor-risk. Detecting a change alone does not tell
  the operator whether a markdown is useful. Test distinct responses to
  a flat curve and to changes in which items are sensitive.

The next test should price the panel's exposure cost and use sparse,
possibly censored observations. Keep the original plans available for
comparison. This experiment does not establish a deployable detector.

## Local results

On Apple M4 Pro, macOS 27.2.1 and Python 3.14.6, both runs proved all 27
planning optima each. The repeat at a424d23 below adds the window breakdown
and counts only week 6 onward for misses and lag. Shared full-horizon economic
metrics reproduced at displayed precision except for three standard CP-SAT
fifth percentiles at 10,000 items (Sudden, Temporary and Local), each lower
by 0.01 percentage point. Parallel search may choose different tied plans.

The runner checks 13 small planning cases by enumeration, forecast ledgers,
confidence thresholds and shipment examples. It tests the monitor against a
known alarm and recovery sequence, perturbs each suffix of signals to check
that decisions through that week cannot change, and verifies transitions.
There were no alarms on stable or volume-surge controls, although one of
90 gradual paths at 100 products entered fallback before evidence arrived.
Neither monitored strategy exceeded the markdown budget in these simulations.
At 10,000 products Monitor-risk gained 0.36% during the 12 sudden-drift weeks
alone but lost 0.30% during the four temporary-drift weeks.

### 100 products

| Case | Early | Any | Fallback | Miss | Lag | Risk used |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | 0.0 | 0.0 | 0.0 | — | — | 0.0 |
| Surge | 0.0 | 0.0 | 0.0 | — | — | 0.0 |
| Sudden | 0.0 | 100.0 | 67.4 | 0.0 | 1.21 | 100.0 |
| Gradual | 1.1 | 100.0 | 54.0 | 0.0 | 3.39 | 100.0 |
| Temporary | 0.0 | 100.0 | 37.3 | 0.0 | 1.17 | 100.0 |
| Local | 0.0 | 48.9 | 19.6 | 51.1 | 4.68 | 48.9 |
| Flat | 0.0 | 100.0 | 67.4 | 0.0 | 1.22 | 100.0 |

| Case | Policy | Mean | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 8.96 |
| Stable | Greedy | 2.92 | 2.93 | 2.35 | 0.00 | 18.47 | 13.06 |
| Stable | Standard | 3.48 | 3.49 | 2.87 | 0.00 | 35.28 | 13.40 |
| Stable | Risk | 1.06 | 1.06 | 0.84 | 0.00 | 0.00 | 29.38 |
| Stable | Adaptive | 2.90 | 2.90 | 2.19 | 0.00 | 0.00 | 12.01 |
| Stable | Monitor-hold | 2.90 | 2.90 | 2.19 | 0.00 | 0.00 | 12.01 |
| Stable | Monitor-risk | 2.90 | 2.90 | 2.19 | 0.00 | 0.00 | 12.01 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 77.15 |
| Surge | Greedy | 2.68 | 2.62 | 2.19 | 0.00 | 9.24 | 77.92 |
| Surge | Standard | 3.15 | 3.04 | 2.46 | 0.00 | 19.24 | 77.92 |
| Surge | Risk | 0.36 | 0.14 | 0.26 | 0.00 | 0.00 | 82.22 |
| Surge | Adaptive | 2.68 | 2.61 | 1.80 | 0.00 | 0.00 | 77.64 |
| Surge | Monitor-hold | 2.68 | 2.61 | 1.80 | 0.00 | 0.00 | 77.64 |
| Surge | Monitor-risk | 2.68 | 2.61 | 1.80 | 0.00 | 0.00 | 77.64 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 8.96 |
| Sudden | Greedy | -0.78 | -2.01 | -1.73 | 87.78 | 13.96 | 2.92 |
| Sudden | Standard | -0.83 | -2.26 | -1.89 | 86.67 | 13.47 | 2.92 |
| Sudden | Risk | 0.76 | 0.66 | 0.35 | 0.00 | 0.00 | 23.26 |
| Sudden | Adaptive | -0.79 | -2.01 | -1.78 | 82.22 | 0.00 | 2.71 |
| Sudden | Monitor-hold | 0.56 | -0.21 | 0.30 | 0.00 | 0.00 | 8.96 |
| Sudden | Monitor-risk | 0.96 | 0.32 | 0.53 | 0.00 | 0.00 | 16.32 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 8.96 |
| Gradual | Greedy | -0.00 | -0.97 | -0.78 | 54.44 | 14.37 | 3.06 |
| Gradual | Standard | 0.07 | -1.06 | -0.75 | 40.00 | 16.39 | 3.06 |
| Gradual | Risk | 0.82 | 0.75 | 0.50 | 0.00 | 0.00 | 25.28 |
| Gradual | Adaptive | -0.01 | -0.97 | -0.88 | 58.89 | 0.00 | 2.99 |
| Gradual | Monitor-hold | 0.92 | 0.28 | 0.60 | 0.00 | 0.00 | 7.71 |
| Gradual | Monitor-risk | 1.24 | 0.70 | 0.79 | 0.00 | 0.00 | 13.61 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 8.96 |
| Temporary | Greedy | 1.66 | -2.10 | 1.08 | 0.00 | 16.88 | 10.00 |
| Temporary | Standard | 2.02 | -2.37 | 1.40 | 0.00 | 28.19 | 10.07 |
| Temporary | Risk | 0.96 | 0.66 | 0.75 | 0.00 | 0.00 | 26.74 |
| Temporary | Adaptive | 1.65 | -2.10 | 1.05 | 0.00 | 0.00 | 9.17 |
| Temporary | Monitor-hold | 1.45 | -0.62 | 1.00 | 0.00 | 0.00 | 9.72 |
| Temporary | Monitor-risk | 1.55 | -0.32 | 1.13 | 0.00 | 0.00 | 14.58 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 8.96 |
| Local | Greedy | 1.97 | 1.66 | 0.71 | 0.00 | 17.22 | 5.42 |
| Local | Standard | 2.40 | 2.04 | 1.11 | 0.00 | 27.50 | 5.62 |
| Local | Risk | 0.96 | 0.93 | 0.54 | 0.00 | 0.00 | 27.36 |
| Local | Adaptive | 1.93 | 1.62 | 0.74 | 0.00 | 0.00 | 5.62 |
| Local | Monitor-hold | 1.69 | 1.29 | 0.66 | 0.00 | 0.00 | 6.67 |
| Local | Monitor-risk | 1.82 | 1.47 | 0.99 | 0.00 | 0.00 | 8.89 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 8.96 |
| Flat | Greedy | 2.27 | 2.07 | 1.88 | 0.00 | 4.51 | 9.72 |
| Flat | Standard | 2.60 | 2.31 | 2.13 | 0.00 | 8.82 | 9.72 |
| Flat | Risk | 0.06 | -0.27 | -0.03 | 13.33 | 0.00 | 14.03 |
| Flat | Adaptive | 2.22 | 2.00 | 1.52 | 0.00 | 0.00 | 9.44 |
| Flat | Monitor-hold | 0.87 | 0.20 | 0.62 | 0.00 | 0.00 | 9.44 |
| Flat | Monitor-risk | 0.70 | -0.02 | 0.46 | 0.00 | 0.00 | 9.44 |

### 1,000 products

| Case | Early | Any | Fallback | Miss | Lag | Risk used |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | 0.0 | 0.0 | 0.0 | — | — | 0.0 |
| Surge | 0.0 | 0.0 | 0.0 | — | — | 0.0 |
| Sudden | 0.0 | 100.0 | 68.8 | 0.0 | 1.00 | 100.0 |
| Gradual | 0.0 | 100.0 | 54.2 | 0.0 | 3.32 | 100.0 |
| Temporary | 0.0 | 100.0 | 37.5 | 0.0 | 1.00 | 100.0 |
| Local | 0.0 | 0.0 | 0.0 | 100.0 | — | 0.0 |
| Flat | 0.0 | 100.0 | 68.8 | 0.0 | 1.00 | 100.0 |

| Case | Policy | Mean | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Stable | Greedy | 2.68 | 2.68 | 2.47 | 0.00 | 17.50 | 0.00 |
| Stable | Standard | 3.63 | 3.62 | 3.57 | 0.00 | 33.19 | 0.21 |
| Stable | Risk | 1.22 | 1.22 | 1.17 | 0.00 | 0.00 | 14.17 |
| Stable | Adaptive | 2.91 | 2.91 | 2.83 | 0.00 | 0.00 | 0.14 |
| Stable | Monitor-hold | 2.91 | 2.91 | 2.83 | 0.00 | 0.00 | 0.14 |
| Stable | Monitor-risk | 2.91 | 2.91 | 2.83 | 0.00 | 0.00 | 0.14 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 75.00 |
| Surge | Greedy | 2.72 | 2.73 | 2.53 | 0.00 | 5.14 | 75.00 |
| Surge | Standard | 3.28 | 3.17 | 3.21 | 0.00 | 8.68 | 75.07 |
| Surge | Risk | 0.40 | 0.13 | 0.35 | 0.00 | 0.00 | 78.61 |
| Surge | Adaptive | 2.73 | 2.66 | 2.56 | 0.00 | 0.00 | 75.07 |
| Surge | Monitor-hold | 2.73 | 2.66 | 2.56 | 0.00 | 0.00 | 75.07 |
| Surge | Monitor-risk | 2.73 | 2.66 | 2.56 | 0.00 | 0.00 | 75.07 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -1.49 | -2.88 | -2.00 | 100.00 | 5.49 | 0.00 |
| Sudden | Standard | -1.17 | -2.78 | -1.56 | 100.00 | 8.68 | 0.07 |
| Sudden | Risk | 0.82 | 0.68 | 0.67 | 0.00 | 0.00 | 5.49 |
| Sudden | Adaptive | -1.08 | -2.42 | -1.62 | 100.00 | 0.00 | 0.07 |
| Sudden | Monitor-hold | 0.58 | -0.20 | 0.52 | 0.00 | 0.00 | 0.07 |
| Sudden | Monitor-risk | 1.01 | 0.37 | 0.88 | 0.00 | 0.00 | 1.67 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Gradual | Greedy | -0.64 | -1.75 | -1.07 | 100.00 | 6.25 | 0.00 |
| Gradual | Standard | -0.20 | -1.47 | -0.52 | 81.11 | 9.31 | 0.07 |
| Gradual | Risk | 0.91 | 0.80 | 0.79 | 0.00 | 0.00 | 7.15 |
| Gradual | Adaptive | -0.27 | -1.33 | -0.68 | 82.22 | 0.00 | 0.07 |
| Gradual | Monitor-hold | 0.92 | 0.26 | 0.85 | 0.00 | 0.00 | 0.07 |
| Gradual | Monitor-risk | 1.26 | 0.70 | 1.14 | 0.00 | 0.00 | 1.46 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Temporary | Greedy | 1.29 | -2.87 | 1.02 | 0.00 | 13.33 | 0.00 |
| Temporary | Standard | 2.03 | -2.76 | 1.89 | 0.00 | 24.58 | 0.14 |
| Temporary | Risk | 1.08 | 0.69 | 1.02 | 0.00 | 0.00 | 10.97 |
| Temporary | Adaptive | 1.58 | -2.41 | 1.39 | 0.00 | 0.00 | 0.14 |
| Temporary | Monitor-hold | 1.49 | -0.60 | 1.43 | 0.00 | 0.00 | 0.14 |
| Temporary | Monitor-risk | 1.62 | -0.26 | 1.56 | 0.00 | 0.00 | 2.85 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Local | Greedy | 1.62 | 1.27 | 1.14 | 0.00 | 10.35 | 0.00 |
| Local | Standard | 2.41 | 2.00 | 1.99 | 0.00 | 11.25 | 0.07 |
| Local | Risk | 1.10 | 1.07 | 0.98 | 0.00 | 0.00 | 10.90 |
| Local | Adaptive | 1.89 | 1.55 | 1.52 | 0.00 | 0.00 | 0.07 |
| Local | Monitor-hold | 1.89 | 1.55 | 1.52 | 0.00 | 0.00 | 0.07 |
| Local | Monitor-risk | 1.89 | 1.55 | 1.52 | 0.00 | 0.00 | 0.07 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.45 | 2.37 | 2.32 | 0.00 | 5.14 | 0.00 |
| Flat | Standard | 2.78 | 2.50 | 2.68 | 0.00 | 8.68 | 0.07 |
| Flat | Risk | 0.10 | -0.28 | 0.07 | 0.00 | 0.00 | 3.61 |
| Flat | Adaptive | 2.32 | 2.12 | 2.12 | 0.00 | 0.00 | 0.07 |
| Flat | Monitor-hold | 0.86 | 0.18 | 0.82 | 0.00 | 0.00 | 0.07 |
| Flat | Monitor-risk | 0.69 | -0.05 | 0.65 | 0.00 | 0.00 | 0.07 |

### 10,000 products

| Case | Early | Any | Fallback | Miss | Lag | Risk used |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | 0.0 | 0.0 | 0.0 | — | — | 0.0 |
| Surge | 0.0 | 0.0 | 0.0 | — | — | 0.0 |
| Sudden | 0.0 | 100.0 | 68.8 | 0.0 | 1.00 | 100.0 |
| Gradual | 0.0 | 100.0 | 55.7 | 0.0 | 3.09 | 100.0 |
| Temporary | 0.0 | 100.0 | 37.5 | 0.0 | 1.00 | 100.0 |
| Local | 0.0 | 0.0 | 0.0 | 100.0 | — | 0.0 |
| Flat | 0.0 | 100.0 | 68.8 | 0.0 | 1.00 | 100.0 |

| Case | Policy | Mean | Window | P05 | Loss | Budget | Rationing |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stable | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Stable | Greedy | 2.78 | 2.78 | 2.72 | 0.00 | 0.21 | 0.00 |
| Stable | Standard | 3.70 | 3.70 | 3.66 | 0.00 | 4.51 | 0.00 |
| Stable | Risk | 1.26 | 1.26 | 1.24 | 0.00 | 0.00 | 0.00 |
| Stable | Adaptive | 2.96 | 2.96 | 2.95 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-hold | 2.96 | 2.96 | 2.95 | 0.00 | 0.00 | 0.00 |
| Stable | Monitor-risk | 2.96 | 2.96 | 2.95 | 0.00 | 0.00 | 0.00 |
| Surge | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 75.00 |
| Surge | Greedy | 2.81 | 2.82 | 2.77 | 0.00 | 0.07 | 75.00 |
| Surge | Standard | 3.33 | 3.21 | 3.29 | 0.00 | 1.39 | 75.00 |
| Surge | Risk | 0.41 | 0.14 | 0.40 | 0.00 | 0.00 | 75.00 |
| Surge | Adaptive | 2.88 | 2.85 | 2.83 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-hold | 2.88 | 2.85 | 2.83 | 0.00 | 0.00 | 75.00 |
| Surge | Monitor-risk | 2.88 | 2.85 | 2.83 | 0.00 | 0.00 | 75.00 |
| Sudden | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Sudden | Greedy | -1.57 | -3.01 | -1.73 | 100.00 | 0.07 | 0.00 |
| Sudden | Standard | -1.22 | -2.86 | -1.38 | 100.00 | 1.39 | 0.00 |
| Sudden | Risk | 0.84 | 0.70 | 0.79 | 0.00 | 0.00 | 0.00 |
| Sudden | Adaptive | -1.21 | -2.60 | -1.43 | 100.00 | 0.00 | 0.00 |
| Sudden | Monitor-hold | 0.58 | -0.22 | 0.56 | 0.00 | 0.00 | 0.00 |
| Sudden | Monitor-risk | 1.01 | 0.36 | 0.96 | 0.00 | 0.00 | 0.00 |
| Gradual | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Gradual | Greedy | -0.68 | -1.83 | -0.81 | 100.00 | 0.07 | 0.00 |
| Gradual | Standard | -0.22 | -1.52 | -0.34 | 100.00 | 1.39 | 0.00 |
| Gradual | Risk | 0.93 | 0.82 | 0.89 | 0.00 | 0.00 | 0.00 |
| Gradual | Adaptive | -0.35 | -1.46 | -0.54 | 100.00 | 0.00 | 0.00 |
| Gradual | Monitor-hold | 0.94 | 0.26 | 0.91 | 0.00 | 0.00 | 0.00 |
| Gradual | Monitor-risk | 1.29 | 0.73 | 1.21 | 0.00 | 0.00 | 0.00 |
| Temporary | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Temporary | Greedy | 1.33 | -3.02 | 1.27 | 0.00 | 0.21 | 0.00 |
| Temporary | Standard | 2.06 | -2.86 | 1.98 | 0.00 | 3.47 | 0.00 |
| Temporary | Risk | 1.12 | 0.70 | 1.09 | 0.00 | 0.00 | 0.00 |
| Temporary | Adaptive | 1.57 | -2.60 | 1.49 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-hold | 1.50 | -0.65 | 1.48 | 0.00 | 0.00 | 0.00 |
| Temporary | Monitor-risk | 1.64 | -0.30 | 1.60 | 0.00 | 0.00 | 0.00 |
| Local | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Local | Greedy | 1.68 | 1.32 | 1.57 | 0.00 | 0.07 | 0.00 |
| Local | Standard | 2.47 | 2.06 | 2.34 | 0.00 | 1.39 | 0.00 |
| Local | Risk | 1.15 | 1.12 | 1.12 | 0.00 | 0.00 | 0.00 |
| Local | Adaptive | 1.92 | 1.57 | 1.81 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-hold | 1.92 | 1.57 | 1.81 | 0.00 | 0.00 | 0.00 |
| Local | Monitor-risk | 1.92 | 1.57 | 1.81 | 0.00 | 0.00 | 0.00 |
| Flat | Hold | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| Flat | Greedy | 2.54 | 2.47 | 2.50 | 0.00 | 0.07 | 0.00 |
| Flat | Standard | 2.84 | 2.55 | 2.81 | 0.00 | 1.39 | 0.00 |
| Flat | Risk | 0.11 | -0.28 | 0.10 | 0.00 | 0.00 | 0.00 |
| Flat | Adaptive | 2.46 | 2.29 | 2.41 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-hold | 0.88 | 0.19 | 0.87 | 0.00 | 0.00 | 0.00 |
| Flat | Monitor-risk | 0.71 | -0.04 | 0.70 | 0.00 | 0.00 | 0.00 |
