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
