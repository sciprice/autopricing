# Model selection stability · December 2026

Does AutoPricing choose a better model when it is judged over several time periods instead
of one?

**Conclusion.** The choice is unstable with a 14-day validation block, and a longer block is
enough to fix most of that. With `validation_size=56` instead of 14, AutoPricing wrongly fell
back to the mean about half as often, and lost 1.8 points less contribution on average with
steady sales and 4.7 points less with sparse sales. Rolling evaluation did slightly better
again, but not by enough to meet the bar set below for adding it to the package.

| Finding | Evidence |
| --- | --- |
| One 14-day block often gives a different answer from the next | Where price had a linear effect and was randomized, the four origins disagreed in 70% to 75% of runs |
| The short validation block is the cause, not too little training data | The linear model was chosen about as often after 42 training days as after 84 |
| A longer block helps today, with no code change | Both conditions of the decision rule hold for `single-56` |
| Rolling evaluation adds little beyond that | The gain with sparse sales was 0.90 points, with an interval from -1.82 to +0.02 |

**What to do.** Use a validation block longer than 14 days when you have the history. These
runs used 42 days to train and 56 to validate.

**What it does not fix.** When prices had followed demand, a longer block chose the
misleading linear model more often. Price-response error rose from 26.7% to 28.7%, and the
contribution lost did not change. When price had no effect, `single-56` still chose the linear
model in 39% of runs. Choosing the linear model is not evidence that price matters.

## Protocol

This section was [committed before the evaluation ran](https://github.com/sciprice/autopricing/commit/d4170f9).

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

<!-- results:start -->

## Provenance

| Item | Value |
| --- | --- |
| AutoPricing | 0.1.0 |
| Benchmark code | [0aeae65](https://github.com/sciprice/autopricing/commit/0aeae654d8e71ebbbf8d5ef394c66294981ca7dc), no local changes |
| Data | Synthetic, synthetic-v1 |
| Seeds | 100 to 599 (500 runs per scenario) |
| Price grid | 21 prices |
| Python | CPython 3.14.6 |
| Platform | macOS-27.2.1-arm64-arm-64bit-Mach-O |
| Run at | 2026-12-25T14:49:44+00:00 |

## Results

### Do the four origins agree?

| Scenario | All chose linear | Split | All chose the mean | Linear, by origin |
| --- | --- | --- | --- | --- |
| `linear-randomized` | 30% | 70% | 0% | 75%, 75%, 73%, 73% |
| `linear-confounded` | 43% | 57% | 0% | 84%, 79%, 83%, 80% |
| `constant-elasticity-randomized` | 100% | 0% | 0% | 100%, 100%, 100%, 100% |
| `intermittent-randomized` | 25% | 75% | 0% | 70%, 70%, 72%, 73% |
| `constant-training-price` | 0% | 0% | 100% | 0%, 0%, 0%, 0% |
| `no-price-response` | 4% | 86% | 10% | 39%, 48%, 45%, 50% |

### How often each rule chose the mean

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `linear-randomized` | 27% | 12% | 10% |
| `linear-confounded` | 20% | 5% | 4% |
| `constant-elasticity-randomized` | 0% | 0% | 0% |
| `intermittent-randomized` | 27% | 14% | 12% |
| `constant-training-price` | 100% | 100% | 100% |
| `no-price-response` | 50% | 61% | 67% |

### Average contribution lost

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `linear-randomized` | 4.23% | 2.48% | 2.31% |
| `linear-confounded` | 13.37% | 13.37% | 13.37% |
| `constant-elasticity-randomized` | 11.40% | 11.33% | 11.33% |
| `intermittent-randomized` | 12.10% | 7.35% | 6.45% |
| `constant-training-price` | 4.46% | 4.46% | 4.46% |
| `no-price-response` | 0.02% | 0.02% | 0.02% |

Differences in percentage points, paired by seed, with 95% intervals.
Negative means the first rule lost less.

| Scenario | `single-56` minus `single-14` | `rolling-4x14` minus `single-14` | `rolling-4x14` minus `single-56` |
| --- | --- | --- | --- |
| `linear-randomized` | -1.75 (-2.23 to -1.27) | -1.93 (-2.40 to -1.45) | -0.18 (-0.35 to -0.00) |
| `linear-confounded` | +0.00 (+0.00 to +0.00) | +0.00 (+0.00 to +0.00) | +0.00 (+0.00 to +0.00) |
| `constant-elasticity-randomized` | -0.07 (-0.20 to +0.06) | -0.07 (-0.20 to +0.06) | +0.00 (+0.00 to +0.00) |
| `intermittent-randomized` | -4.75 (-6.44 to -3.06) | -5.65 (-7.26 to -4.03) | -0.90 (-1.82 to +0.02) |
| `constant-training-price` | +0.00 (+0.00 to +0.00) | +0.00 (+0.00 to +0.00) | +0.00 (+0.00 to +0.00) |
| `no-price-response` | +0.00 (+0.00 to +0.00) | +0.00 (+0.00 to +0.00) | +0.00 (+0.00 to +0.00) |

### Average price-response error

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `linear-randomized` | 7.26% | 5.57% | 5.41% |
| `linear-confounded` | 26.72% | 28.73% | 28.78% |
| `constant-elasticity-randomized` | 30.37% | 30.30% | 30.30% |
| `intermittent-randomized` | 16.30% | 13.49% | 12.80% |
| `constant-training-price` | 7.74% | 7.74% | 7.74% |
| `no-price-response` | 3.87% | 3.80% | 3.81% |

### Average test error, units per day

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `linear-randomized` | 6.46 | 6.37 | 6.35 |
| `linear-confounded` | 3.96 | 3.89 | 3.89 |
| `constant-elasticity-randomized` | 18.31 | 18.27 | 18.27 |
| `intermittent-randomized` | 0.90 | 0.89 | 0.89 |
| `constant-training-price` | 4.75 | 4.75 | 4.75 |
| `no-price-response` | 6.20 | 6.20 | 6.20 |

### Contribution lost by each model, whichever was chosen

| Scenario | Mean model, average | Linear model, average | Linear model, median |
| --- | --- | --- | --- |
| `linear-randomized` | 12.83% | 1.27% | 0.46% |
| `linear-confounded` | 13.37% | 13.37% | 13.42% |
| `constant-elasticity-randomized` | 45.24% | 11.33% | 11.43% |
| `intermittent-randomized` | 39.13% | 2.27% | 0.51% |
| `constant-training-price` | 4.46% | 1.54% | 0.48% |
| `no-price-response` | 0.00% | 0.02% | 0.00% |

<!-- results:end -->

In `linear-randomized`, the interval for `rolling-4x14` minus `single-56` is -0.345 to -0.005
before rounding, so it just excludes zero.

## Reproduce

The [raw result](2026-12-selection-stability.json) holds every run. From a clean checkout of
the commit above:

```sh
uv run --no-project --isolated --python 3.14 --with autopricing==0.1.0 \
  python -m benchmarks.rolling --output benchmark-results/rolling.json
```

CPython 3.11.13 and 3.14.6 made the same choice in every run and gave the same tables. A
separate NumPy calculation also matched every choice.

## Limits

- The data is synthetic and demand never changes over time. If your demand drifts, a longer
  validation block judges models on older days, after training on fewer. The
  [demand drift report](2026-12-demand-drift.md) measures that cost.
- Only one history length, 98 days, and one longer block, 56 days, were tested. This does not
  show that 56 is the best size.
- `no-price-response` is a weak test of the second condition. When price has no effect, the
  highest price is best, and a small false slope rarely changes that choice. Look at how often
  the linear model was chosen, not only at contribution lost.
- `rolling-4x14` was compared with the current choice between two models. It could matter more
  with more models to choose from.
