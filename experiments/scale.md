# Weekly pricing at catalog scale

This isolated experiment extends the [small-grid comparison](README.md).
The catalogs and rules are synthetic. There is no historical fitting, split
or holdout. The objective is projected contribution in cents for one week.

## Protocol

Run seeds 0, 1 and 2 at 100, 1,000 and 10,000 products. Compare unchanged
prices, a feasible greedy policy and single-worker CP-SAT with a 30-second
solve budget per catalog. Charge model construction separately. Measure peak
resident memory in a fresh process per catalog. Verify small instances against
complete enumeration first. Check all returned plans independently, record
the solver bound and distinguish feasible solutions from proven optima.

Use five prices ending in .99 per product, with a 25% minimum gross margin
per item, a stock limit, a minimum premium price gap of $1 per product pair,
a 20% limit on changed prices, a shared markdown budget and a weekly
fulfillment limit. Include current prices as a known feasible fallback.

## Inputs and baselines

The catalogs are nested by seed. Each standard item starts at $9.99–$29.99
and its premium partner starts $2 higher. Candidate prices move by −$2, −$1,
$0, $1 or $2. Draw integer cost percentages from 45 through 74 and round cost
down to cents. Draw weekly demand at the current price from 10 through 50
units and the drop per $1 increase from one through half that demand, rounded
down. Stock ranges from current demand to twice that amount. All draws are
uniform integers. These illustrative curves assume no substitution between
products, replenishment or uncertainty.

Exclude candidates whose demand exceeds stock or whose margin falls below
25% of selling price. Cap total units at 101% of unchanged volume rounded
down. Limit markdown spend to $2 times catalog size, counting each price
reduction times projected units sold. Price increases do not offset markdowns.
Use integer cents throughout. Maximize the sum of unit margin times weekly units.

Greedy ranks individual moves by descending incremental contribution, then
product index and price step, and accepts profitable moves that still fit.
It visits each move once and changes each product at most once. CP-SAT gets
the full greedy plan as a hint. Its time is additional to greedy. A separate
Python calculation checks selected steps, margins, stock, pair spacing, change
count, spend, volume and contribution. Enumerate all five-way choices for six
products and all plans with up to two changes for ten products, the maximum
allowed at that size. Compare exact objectives on seeds 0–2 for both sizes.

## Reproduction

Use uv with Python 3.14 on macOS or Linux. Both commands use the existing
script lock, separate from AutoPricing and its CI. The second is a follow-up
on the same 10,000-product inputs after observing the single-worker results.
It uses eight solver workers, so it has a larger CPU budget. Timed and parallel
search can produce different incumbents and bounds even with fixed seeds.

```sh
uv run --locked --script experiments/portfolio.py --scale
uv run --locked --script experiments/portfolio.py --scale --parallel
```

Solver seed 42, linearization level 2. The parent runs the exact checks with
one worker. Each catalog process prints a JSON record. Time greedy including
candidate filtering and baseline verification, then model construction, then
the solver call. Exclude startup, input generation and final verification from
those timings. Report process peak RSS including Python and imported libraries.

## Local results

Apple M4 Pro, macOS 27.2.1, Python 3.14.6, OR-Tools 9.15.6755. The
single-worker run preceded the extra ten-item checks and worker selector
in 3b4179d. The model, inputs and timing boundaries were unchanged. All six
small comparisons matched exactly. All twelve measured plans passed validation.

Medians across three seeds follow. Gains compare projected contribution against
each baseline on the same seed before taking the median. Solve time excludes
the preceding greedy and build stages.

| Products | Workers | Greedy ms | Build ms | Solve s | Peak MiB | vs unchanged | vs greedy |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 1 | 0.12 | 4.18 | 0.0144 | 100.5 | 4.174% | 1.046% |
| 1,000 | 1 | 2.62 | 38.49 | 0.3331 | 129.6 | 3.836% | 1.001% |
| 10,000 | 1 | 13.20 | 414.02 | 30.0066 | 464.1 | 2.845% | 0% |
| 10,000 | 8 | 14.29 | 423.61 | 11.3670 | 2,372.4 | 3.725% | 0.888% |

### Per-catalog evidence

All four monetary columns are cents. Gap is the solver upper bound less the
returned contribution, divided by that contribution. It measures remaining
uncertainty at termination, independent of the later eight-worker run.

| Products | Workers | Seed | Status | Unchanged | Greedy | CP-SAT | Bound | Gap | Solve s | Peak MiB |
| ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 100 | 1 | 0 | OPTIMAL | 2,155,387 | 2,239,987 | 2,245,354 | 2,245,354 | 0.0000% | 0.0144 | 100.5 |
| 100 | 1 | 1 | OPTIMAL | 2,428,095 | 2,515,995 | 2,542,321 | 2,542,321 | 0.0000% | 0.0116 | 100.4 |
| 100 | 1 | 2 | OPTIMAL | 2,452,361 | 2,515,704 | 2,542,238 | 2,542,238 | 0.0000% | 0.0194 | 100.7 |
| 1,000 | 1 | 0 | OPTIMAL | 25,232,021 | 25,945,746 | 26,205,530 | 26,205,530 | 0.0000% | 0.3222 | 126.3 |
| 1,000 | 1 | 1 | OPTIMAL | 25,823,874 | 26,587,387 | 26,814,409 | 26,814,409 | 0.0000% | 0.3331 | 129.6 |
| 1,000 | 1 | 2 | OPTIMAL | 26,276,035 | 26,985,787 | 27,280,313 | 27,280,313 | 0.0000% | 0.4005 | 130.4 |
| 10,000 | 1 | 0 | FEASIBLE | 255,233,401 | 262,517,751 | 262,517,751 | 266,223,284 | 1.4115% | 30.0058 | 378.8 |
| 10,000 | 1 | 1 | FEASIBLE | 254,327,136 | 261,367,770 | 261,367,770 | 267,770,056 | 2.4495% | 30.0337 | 601.8 |
| 10,000 | 1 | 2 | FEASIBLE | 257,395,144 | 264,717,449 | 264,717,449 | 268,345,887 | 1.3707% | 30.0066 | 464.1 |
| 10,000 | 8 | 0 | OPTIMAL | 255,233,401 | 262,517,751 | 264,740,593 | 264,740,593 | 0.0000% | 11.5898 | 1966.1 |
| 10,000 | 8 | 1 | OPTIMAL | 254,327,136 | 261,367,770 | 263,710,810 | 263,710,810 | 0.0000% | 11.3670 | 2372.4 |
| 10,000 | 8 | 2 | OPTIMAL | 257,395,144 | 264,717,449 | 267,067,244 | 267,067,244 | 0.0000% | 10.9571 | 2634.6 |

### Interpretation

At 10,000 products one worker returned the greedy contribution every time.
Eight workers proved all three optima within 12 seconds, with peak memory
reaching 2,635 MiB. Each optimal plan used all 2,000 price changes and the
full $20,000 markdown budget. For a quick answer the greedy method is a
useful baseline. For a scheduled run, the extra computation improved modeled
contribution by about 0.9% over that baseline.

These three catalogs per size on one machine do not establish a latency
guarantee or realized profit. The paired structure is simple, current prices
are feasible by design, and demand is known exactly. Test more varied policy
structures and demand error before considering a public optimizer.
