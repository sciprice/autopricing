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
