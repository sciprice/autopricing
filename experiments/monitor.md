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
