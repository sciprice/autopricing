# Validation length when demand drifts · December 2026

Does a longer validation block still help when demand changes over time?

## Protocol

This section was committed before the evaluation ran.

The [selection stability report](2026-12-selection-stability.md) found that validating on 56
days was more reliable than on 14, but its demand never changed. A longer block judges models
on older days, after training on fewer. This study repeats the comparison with changing demand.

- **Rules.** `single-14`, `single-56` and `rolling-4x14`, exactly as in that report. The history
  is 98 days and the test block is the 14 days after it.
- **Truth.** A price choice is judged against the true demand averaged over the 14 test days,
  not over the history.
- **Data.** Synthetic, one product, with randomized prices from 8 to 12, a unit cost of 2 and
  an unobserved shock. The sparse scenarios use prices from 4 to 10, a unit cost of 1 and no
  shock. Gradual changes run from the first to the last of the 112 days.
- **Seeds.** 600 to 1099, which no earlier report used.

| Scenario | True units per day | Change |
| --- | --- | --- |
| `steady` | 50 - 3 × price | None |
| `level-falls` | From 62 - 3 × price to 50 - 3 × price | Gradual |
| `level-rises` | From 50 - 3 × price to 62 - 3 × price | Gradual |
| `level-drops` | 62 - 3 × price, then 50 - 3 × price | Sudden, after 70 days |
| `response-weakens` | From 65 - 4.5 × price to 35 - 1.5 × price | Gradual |
| `response-strengthens` | From 35 - 1.5 × price to 65 - 4.5 × price | Gradual |
| `response-disappears` | 50 - 3 × price, then 20 at every price | Sudden, after 70 days |
| `response-appears` | 20 at every price, then 50 - 3 × price | Sudden, after 70 days |
| `sparse-steady` | 3 - 0.25 × price | None |
| `sparse-falls` | From 4.5 - 0.25 × price to 3 - 0.25 × price | Gradual |

The two sudden response changes are meant to be hard for `single-56`. Half of its validation
days come before the change, while all 14 days of `single-14` come after it.

**Main measure.** Average contribution lost, `single-56` minus `single-14`, paired by seed with
a 95% normal interval. The longer block *helps* in a scenario if the interval is below zero and
*hurts* if it is above zero.

**Decision rule** for the quickstart advice to validate on a longer block, over the eight
scenarios that change:

1. If the longer block hurts in four or more, withdraw the advice.
2. Otherwise keep it, and name every kind of change in which it hurts.

`rolling-4x14` is worth reconsidering only if it beats `single-56` in at least five of the eight
and loses in none, by the same intervals.
