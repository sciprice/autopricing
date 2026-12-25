# Fitting on recent days only · December 2026

When demand changes over time, is it better to give AutoPricing only the most recent days?

## Protocol

This section was committed before the evaluation ran.

AutoPricing fits its final model on every day before the test block, so after a change it
describes average past demand. The [demand drift report](2026-12-demand-drift.md) found large
errors for that reason. A shorter history is more current but noisier. Users can do this in
0.1.0 by passing fewer rows.

| Rule | Days given to AutoPricing | Of which validation |
| --- | --- | --- |
| `all-98` | All 98 days before the test block | The last 56 |
| `recent-56` | The last 56 | The last 28 |
| `recent-28` | The last 28 | The last 14 |

- `all-98` is the current advice and the reference. The shorter rules also validate on about
  half of their days, so the comparison covers fitting and model choice together.
- **Data.** The ten scenarios of the demand drift report, unchanged. Two are steady and eight
  change. The test block is the last 14 of 112 days, and no rule sees it.
- **Truth.** The true demand averaged over the 14 test days.
- **Seeds.** 1100 to 1599, which no earlier report used.
- **Price choice.** AutoPricing projects only within the prices it was fitted on, and fewer
  days cover a narrower range. Each rule therefore chooses among 21 evenly spaced prices in its
  own range. All are compared with the best price found in any of the three ranges.
- **Main measure.** Average contribution lost, minus that of `all-98`, paired by seed with a 95%
  normal interval. A rule *helps* if the interval is below zero and *hurts* if it is above.
- **Also reported.** Price-response error and test error, both only over the prices that all
  three rules cover, and how often each rule chooses the mean.

**Decision rule**, for each of the two shorter rules:

1. If it helps in at least five of the eight changing scenarios and hurts in neither steady
   one, recommend it in general.
2. If it helps in at least five of the eight but hurts in a steady one, recommend it only when
   the user has reason to think demand has changed, and state the cost of being wrong.
3. Otherwise, do not recommend it.
