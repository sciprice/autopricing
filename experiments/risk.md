# Risk-aware weekly repricing

## Protocol fixed before evaluation

Use the [scale model](scale.md) and [demand-error tests](uncertainty.md)
with fresh catalog seeds 3, 4 and 5. Compare unchanged prices, greedy,
standard CP-SAT and a conservative CP-SAT policy. Use the same constraints,
forecast inputs, one-week horizon and 30 seconds per solve. Use one worker
for 100 and 1,000 products and eight workers for 10,000. No fitting or
historical split applies.

Reserve 20% of the markdown budget in the conservative plan. For each item,
cross levels of 80%, 100% and 120% of forecast units with three slopes
in units per dollar. Use half and 1.5 times the forecast slope, plus 25%
of original units per dollar as a common fractional response. The latter
approximates the midpoint of the generator's slope range when individual
estimates are unreliable. These are illustrative choices, not fitted values.

At each candidate price compute the smallest contribution gain over holding
that item's price in those nine cases, clipping units to stock and flooring
at zero. Permit only strictly positive worst-case moves or no change. Maximize
the sum of these floors under the original nominal constraints and reduced
budget. This is a stress score before shared rationing. It cannot guarantee
a portfolio gain or prevent overspending under unseen demand.

Freeze all plans before scoring the same paired hidden curves. For each
scenario measure mean and fifth-percentile contributions relative to unchanged,
loss frequency, budget overruns and capacity pressure. Compare conservative
decisions directly with greedy and standard decisions. Check the new objective
against small exhaustive searches and verify feasibility independently.

## Findings

Keep this policy experimental. Under combined independent noise the standard
solver earned the largest mean simulated contribution at every size. When
product sensitivities were shuffled, the conservative policy gained 0.54–0.71%
over unchanged prices while standard CP-SAT lost 3.06–3.75%. At 100 products
even the conservative plan lost to unchanged prices in 4.33% of shuffled draws.
No frequencies are assigned to the different kinds of error.

The stress rule has a strong bias toward markdowns. At 80% demand and a
quarter of forecast units lost per dollar, a $1 increase would only help if
current unit margin were below $2.20. A $2 increase requires margin below
$1.20. Every generated item has at least $2.60 margin. Thus only price cuts
survive. This explains why a flat response hurt the conservative policy on
every catalog and why it could use up fulfillment capacity even when the
standard plan had room. At 1,000 products with combined noise, rationing
occurred in 12% of conservative draws and zero standard draws.

The conservative plans never exceeded the original markdown budget in this
test. They used just 48–55.5% of that budget at forecast demand, below even
the 80% planning cap. The experiment does not establish that the reserve
caused the improvement. Test a reserve alone and a rule that keeps prices
unchanged when there is little evidence for a response before adoption.

## Reproduction and checks

Run on macOS or Linux with Python 3.14 and uv. The script uses the existing
experiment lock. The core package has no new dependencies.

```sh
uv run --locked --script experiments/portfolio.py --risk
```

The solver uses seed 42. Standard CP-SAT starts with the greedy hint and the
conservative model starts with unchanged prices. Scores use twentieths of a
cent for exact integer arithmetic. The runner checks scores against rational
arithmetic and enumerates all allowable changes on four ten-product cases,
including a hand-designed capacity boundary. It also runs the six original
small checks, shipment examples and exact forecast ledger comparisons.
Each solve emits status, relative gap and solver seconds to stderr.

On an Apple M4 Pro with Python 3.14.6 and OR-Tools 9.15.6755, both objectives
were proven optimal on all nine catalogs. Conservative plans changed 2–3,
24–26 and 239–248 products respectively. These are results for synthetic
demand. Optimality only applies to the specified planning objective.

## Reading the results

All values are percentages. U is unchanged, G greedy, S standard and R
risk-aware. Mean and P05 are the average and fifth percentile of paired weekly
contribution changes relative to U. Loss is the frequency of falling below U.
R vs G/S gives mean paired changes relative to each active baseline. Budget
shows how often shipped markdowns exceeded the original limit. Cap shows
how often orders after stock clipping required proportional rationing.
Budget breaches stay in the sample. Differences within 0.000001 cent count
as ties in loss and budget checks.

Each of the first four cases has three catalogs, so percentiles are descriptive.
The other cases each pool 100 draws per catalog. Both combines independent
level errors up to 20% and slope errors up to 50%. Shuffled permutes fractional
price responses across items. Half shuffled averages those responses with
the original ones. Catalogs share prefixes across sizes. See the linked
demand-error protocol for all input distributions, random streams and scoring.

### 100 products

| Case | Mean G/S/R | P05 G/S/R | Loss G/S/R | R vs G/S | Budget G/S/R | Cap U/G/S/R |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Forecast | 2.59 / 3.34 / 1.02 | 2.14 / 2.97 / 0.92 | 0.00 / 0.00 / 0.00 | -1.53 / -2.25 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level -20% | 2.69 / 3.50 / 1.34 | 2.20 / 3.15 / 1.22 | 0.00 / 0.00 / 0.00 | -1.32 / -2.09 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level +20% | 2.38 / 3.20 / -0.05 | 1.94 / 2.69 / -0.07 | 0.00 / 0.00 / 100.00 | -2.37 / -3.14 | 0.00 / 0.00 / 0.00 | 100.00 / 100.00 / 100.00 / 100.00 |
| Flat response | 2.15 / 2.70 / -0.27 | 1.80 / 2.26 / -0.29 | 0.00 / 0.00 / 100.00 | -2.37 / -2.89 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level noise | 2.53 / 3.30 / 0.75 | 1.94 / 2.79 / 0.01 | 0.00 / 0.00 / 4.00 | -1.74 / -2.47 | 42.00 / 20.67 / 0.00 | 16.67 / 17.67 / 13.33 / 36.00 |
| Slope noise | 2.54 / 3.26 / 0.93 | 1.77 / 2.58 / 0.60 | 0.00 / 0.00 / 0.00 | -1.57 / -2.26 | 37.67 / 17.00 / 0.00 | 0.00 / 0.00 / 0.00 / 27.33 |
| Both | 2.51 / 3.24 / 0.72 | 1.80 / 2.59 / -0.01 | 0.00 / 0.00 / 6.33 | -1.74 / -2.44 | 38.67 / 21.67 / 0.00 | 16.67 / 15.00 / 13.00 / 36.67 |
| Half shuffled | -0.29 / -0.20 / 0.78 | -1.57 / -1.29 / 0.52 | 59.67 / 60.67 / 0.00 | 1.07 / 0.99 | 13.00 / 0.33 / 0.00 | 0.00 / 0.00 / 0.00 / 3.00 |
| Shuffled | -3.17 / -3.75 / 0.54 | -5.62 / -5.92 / 0.02 | 99.33 / 99.67 / 4.33 | 3.86 / 4.48 | 16.00 / 1.33 / 0.00 | 0.00 / 0.00 / 0.00 / 3.00 |

### 1,000 products

| Case | Mean G/S/R | P05 G/S/R | Loss G/S/R | R vs G/S | Budget G/S/R | Cap U/G/S/R |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Forecast | 2.60 / 3.58 / 1.29 | 2.45 / 3.48 / 1.28 | 0.00 / 0.00 / 0.00 | -1.28 / -2.21 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level -20% | 2.66 / 3.86 / 1.68 | 2.50 / 3.77 / 1.66 | 0.00 / 0.00 / 0.00 | -0.96 / -2.10 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level +20% | 2.69 / 3.12 / 0.15 | 2.55 / 2.96 / 0.11 | 0.00 / 0.00 / 0.00 | -2.47 / -2.89 | 0.00 / 0.00 / 0.00 | 100.00 / 100.00 / 100.00 / 100.00 |
| Flat response | 2.36 / 2.47 / -0.27 | 2.16 / 2.29 / -0.27 | 0.00 / 0.00 / 100.00 | -2.57 / -2.68 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level noise | 2.60 / 3.58 / 1.24 | 2.42 / 3.40 / 1.07 | 0.00 / 0.00 / 0.00 | -1.33 / -2.26 | 25.67 / 29.00 / 0.00 | 0.00 / 0.00 / 0.00 / 14.00 |
| Slope noise | 2.52 / 3.51 / 1.23 | 2.25 / 3.26 / 1.09 | 0.00 / 0.00 / 0.00 | -1.25 / -2.20 | 16.67 / 29.00 / 0.00 | 0.00 / 0.00 / 0.00 / 32.00 |
| Both | 2.54 / 3.53 / 1.21 | 2.25 / 3.26 / 0.97 | 0.00 / 0.00 / 0.00 | -1.30 / -2.24 | 17.33 / 25.33 / 0.00 | 0.00 / 0.00 / 0.00 / 12.00 |
| Half shuffled | -0.24 / 0.26 / 1.00 | -0.63 / -0.16 / 0.90 | 82.33 / 14.67 / 0.00 | 1.25 / 0.73 | 0.67 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Shuffled | -3.11 / -3.06 / 0.71 | -4.06 / -4.08 / 0.51 | 100.00 / 100.00 / 0.00 | 3.94 / 3.89 | 0.33 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |

### 10,000 products

| Case | Mean G/S/R | P05 G/S/R | Loss G/S/R | R vs G/S | Budget G/S/R | Cap U/G/S/R |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Forecast | 2.76 / 3.69 / 1.30 | 2.74 / 3.66 / 1.29 | 0.00 / 0.00 / 0.00 | -1.42 / -2.30 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level -20% | 2.84 / 3.98 / 1.69 | 2.83 / 3.94 / 1.68 | 0.00 / 0.00 / 0.00 | -1.12 / -2.20 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level +20% | 2.80 / 3.22 / 0.16 | 2.72 / 3.17 / 0.15 | 0.00 / 0.00 / 0.00 | -2.57 / -2.97 | 0.00 / 0.00 / 0.00 | 100.00 / 100.00 / 100.00 / 100.00 |
| Flat response | 2.42 / 2.53 / -0.28 | 2.36 / 2.48 / -0.28 | 0.00 / 0.00 / 100.00 | -2.64 / -2.74 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Level noise | 2.77 / 3.69 / 1.27 | 2.72 / 3.64 / 1.26 | 0.00 / 0.00 / 0.00 | -1.45 / -2.33 | 1.67 / 8.67 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Slope noise | 2.69 / 3.63 / 1.26 | 2.62 / 3.55 / 1.21 | 0.00 / 0.00 / 0.00 | -1.39 / -2.28 | 0.33 / 7.33 / 0.00 | 0.00 / 0.00 / 0.00 / 14.33 |
| Both | 2.71 / 3.64 / 1.24 | 2.63 / 3.55 / 1.19 | 0.00 / 0.00 / 0.00 | -1.42 / -2.31 | 0.33 / 2.67 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Half shuffled | -0.18 / 0.31 / 1.01 | -0.30 / 0.18 / 0.97 | 99.33 / 0.00 / 0.00 | 1.19 / 0.69 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |
| Shuffled | -3.14 / -3.06 / 0.71 | -3.40 / -3.34 / 0.65 | 100.00 / 100.00 / 0.00 | 3.98 / 3.89 | 0.00 / 0.00 / 0.00 | 0.00 / 0.00 / 0.00 / 0.00 |

A full repeat at runner revision 7b9a62c reproduced all displayed metrics
and optimal statuses. The first run preceded the extra hand-designed search
check and a column label edit. Solver timing varied and the runs overlapped,
so these measurements support decision comparisons, not speed claims.
