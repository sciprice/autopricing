# Model selection stability · December 2026

Does AutoPricing choose a better model when it is judged over several time periods instead
of one?

## Protocol

This section was committed before the evaluation ran.

`fit_demand` chooses between the mean and a linear price response on one validation block.
Three ways to make that choice are compared on the same 98 days of history. The final 14
days are the test block, and no rule sees them.

| Rule | Training days | Validation days | Available in 0.1.0 |
| --- | --- | --- | --- |
| `single-14` | 84 | The last 14 | Yes, with `validation_size=14` |
| `single-56` | 42 | The last 56 | Yes, with `validation_size=56` |
| `rolling-4x14` | 42, 56, 70, then 84 | The 14 days after each training block | No |

- `rolling-4x14` averages each model's error over the four blocks. They cover the same 56
  days as `single-56`, so comparing those two isolates the effect of moving the origin.
- Every rule picks the lower mean absolute error, and the mean wins ties. A rule considers the
  linear model only if prices varied in each of its training blocks. The chosen model is
  refitted on all 98 days.
- **Data.** The five [synthetic scenarios](../benchmarks.md), plus `no-price-response`, where
  price has no effect on demand. The five all have a real price effect, so alone they would
  favor any rule that chooses the linear model more often.
- **Seeds.** 100 to 599, which no earlier report used.
- **Main measure.** Contribution lost by choosing the price that looks best, as a share of the
  best possible, averaged over runs. Differences from `single-14` are paired by seed, with 95%
  normal intervals.
- **Also reported.** How often the four origins agree, how often each rule chooses the mean,
  price-response error and test error.

**Decision rule.** A rule is worth proposing over `single-14` if both hold:

1. It lowers the average contribution lost in `linear-randomized` and in
   `intermittent-randomized`, with intervals that exclude zero.
2. In every other scenario, the average contribution lost rises by no more than one
   percentage point.

`rolling-4x14` is worth new code only if it also beats `single-56` on the first condition.
Otherwise, advice about `validation_size` is enough.
