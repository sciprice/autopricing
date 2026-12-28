# Choosing one price per product under shared constraints

Run from the repository root with uv and Python 3.14 available.

```sh
uv run --locked --script experiments/portfolio.py
```

The script uses its own lock and environment. It does not import AutoPricing or
change the package dependency graph. Run it separately from the ordinary test suite.

## Design

Maximize one day's total projected contribution in integer cents. For each size,
use Python Random seeds 0–9. Products have a cost of 150–400 cents and demand
of 20–40 units at 500 cents. Each of three successive 100-cent increases reduces
demand by a fixed 2–6 units per product. Draw each parameter uniformly over
integers. Contribution equals units times price less unit cost, with the margin
computed before multiplication. Total demand must fit 20 units per product pooled
across the portfolio. Product two must cost the buyer at least 100 cents more
than product one. No fitting, historical split or sales data are involved.

Exhaustive search visits every tuple. CP-SAT chooses one binary flag per product
to set to one, from four options. Use one worker, seed 42 and a ten-second
limit per solve. Recheck the selected prices and totals in Python. Require exact
agreement in cents or matching infeasibility. Tied plans can differ. Any status
other than optimal or infeasible fails the run. Three hand checks exercise a tie,
a tighter capacity that leaves one choice and an impossible capacity.

## Local results

Script revision 99ae75b, Apple M4 Pro, macOS 27.2.1, CPython 3.14.6,
OR-Tools 9.15.6755. All 90 paired comparisons and three hand cases passed.

| Products | Combinations | Optimal cases | Infeasible cases | Enumeration ms | CP-SAT ms |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 3 | 64 | 6 | 4 | 0.014 | 0.284 |
| 6 | 4,096 | 6 | 4 | 1.049 | 0.482 |
| 9 | 262,144 | 7 | 3 | 82.273 | 0.850 |

Each column reports median elapsed time over ten seeds with three repetitions
each, including infeasible cases. Method order alternates. Timings include model
construction, solving and solution checks, excluding imports and input generation.
The hand cases run first. These are indicative timings on one machine. Easy
infeasibility proofs can favor CP-SAT. Enumeration has no pruning. Neither the
crossover nor the speed ratio generalizes to other constraints or larger catalogs.

Continue evaluating CP-SAT for linked decisions. This comparison tests fixed
synthetic inputs only. It provides no evidence of demand accuracy, causal effects
or realized profit.
