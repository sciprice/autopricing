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
