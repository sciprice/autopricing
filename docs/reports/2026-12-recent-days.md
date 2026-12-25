# Fitting on recent days only · December 2026

When demand changes over time, is it better to give AutoPricing only the most recent days?

**Conclusion.** Yes, if you have reason to think demand has changed, and no if it has not.
Giving AutoPricing the last 56 days instead of 98 lost less contribution in six of the eight
kinds of change and more in none. When demand was steady it lost more: 1.2 points with steady
sales and 5.6 points with sparse sales. The last 28 days were too few to recommend.

| Situation | `recent-56` compared with `all-98`, contribution lost |
| --- | --- |
| Price suddenly stops mattering | 5.5 points less |
| Price suddenly starts to matter | 2.4 points less |
| Price matters less over time | 2.0 points less |
| Price matters more over time | 1.8 points less |
| Sparse demand falls gradually | 1.3 points less |
| Demand rises gradually | 0.2 points less |
| Demand falls gradually or drops suddenly | No clear difference |
| Demand is steady | 1.2 points more |
| Sparse demand is steady | 5.6 points more |

**What to do.** Use the whole history by default. If something you know about changed demand,
such as a new competitor or a relaunch, pass only recent rows. For daily data with 14 test days:

```python
study = fit_demand(rows[-70:], validation_size=28, test_size=14)
```

**Projected units improved more than price choices.** With `recent-56`, price-response error
fell in all eight kinds of change, for example from 28.9% to 18.9% when demand fell gradually.
The best price often stayed similar when only the level of demand moved, so contribution
changed less. Large errors remain: 30.0% after a sudden drop, because 28 of the 56 days came
before it.

## Protocol

This section was [committed before the evaluation ran](https://github.com/sciprice/autopricing/commit/7a28923).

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

<!-- results:start -->

## Provenance

| Item | Value |
| --- | --- |
| AutoPricing | 0.1.0 |
| Benchmark code | [86c07f2](https://github.com/sciprice/autopricing/commit/86c07f2d58f37d882bb1f9889bb8fa1d68d7c00f), no local changes |
| Data | Synthetic, synthetic-drift-v1 |
| Seeds | 1100 to 1599 (500 runs per scenario) |
| Price grid | 21 prices |
| Python | CPython 3.14.6 |
| Platform | macOS-27.2.1-arm64-arm-64bit-Mach-O |
| Run at | 2026-12-25T15:35:27+00:00 |

## Results

### Average contribution lost

| Scenario | `all-98` | `recent-56` | `recent-28` |
| --- | --- | --- | --- |
| `steady` | 2.52% | 3.75% | 5.45% |
| `level-falls` | 4.56% | 4.73% | 5.66% |
| `level-rises` | 1.85% | 1.63% | 1.70% |
| `level-drops` | 6.86% | 6.85% | 5.35% |
| `response-weakens` | 6.09% | 4.07% | 3.32% |
| `response-strengthens` | 7.94% | 6.15% | 8.68% |
| `response-disappears` | 8.09% | 2.61% | 2.03% |
| `response-appears` | 12.28% | 9.87% | 5.93% |
| `sparse-steady` | 6.76% | 12.40% | 17.10% |
| `sparse-falls` | 16.26% | 14.92% | 15.13% |

Differences in percentage points, paired by seed, with 95% intervals. Negative means the
shorter history did better.

| Scenario | `recent-56` minus `all-98` | `recent-28` minus `all-98` |
| --- | --- | --- |
| `steady` | +1.24 (+0.81 to +1.66), hurts | +2.93 (+2.41 to +3.45), hurts |
| `level-falls` | +0.17 (-0.29 to +0.64), unclear | +1.10 (+0.57 to +1.64), hurts |
| `level-rises` | -0.22 (-0.35 to -0.08), helps | -0.15 (-0.35 to +0.06), unclear |
| `level-drops` | -0.00 (-0.48 to +0.48), unclear | -1.50 (-2.11 to -0.89), helps |
| `response-weakens` | -2.02 (-2.36 to -1.69), helps | -2.77 (-3.20 to -2.34), helps |
| `response-strengthens` | -1.80 (-2.73 to -0.86), helps | +0.74 (-0.46 to +1.93), unclear |
| `response-disappears` | -5.48 (-6.37 to -4.60), helps | -6.06 (-6.95 to -5.17), helps |
| `response-appears` | -2.41 (-2.79 to -2.03), helps | -6.35 (-6.83 to -5.87), helps |
| `sparse-steady` | +5.64 (+4.14 to +7.14), hurts | +10.33 (+8.64 to +12.03), hurts |
| `sparse-falls` | -1.34 (-2.59 to -0.08), helps | -1.13 (-2.61 to +0.34), unclear |

Counts over the eight changing scenarios, then the two steady ones:

| Rule | Helps | Hurts | Unclear | `steady` | `sparse-steady` |
| --- | --- | --- | --- | --- | --- |
| `recent-56` | 6 | 0 | 2 | hurts | hurts |
| `recent-28` | 4 | 1 | 3 | hurts | hurts |

### Average price-response error

| Scenario | `all-98` | `recent-56` | `recent-28` |
| --- | --- | --- | --- |
| `steady` | 5.35% | 7.37% | 10.25% |
| `level-falls` | 28.93% | 18.93% | 14.25% |
| `level-rises` | 19.54% | 12.37% | 9.44% |
| `level-drops` | 42.61% | 30.03% | 10.06% |
| `response-weakens` | 8.69% | 8.08% | 9.30% |
| `response-strengthens` | 8.58% | 8.06% | 10.79% |
| `response-disappears` | 7.78% | 5.51% | 7.30% |
| `response-appears` | 12.72% | 11.25% | 10.74% |
| `sparse-steady` | 12.40% | 17.33% | 23.75% |
| `sparse-falls` | 56.59% | 37.26% | 29.67% |

Differences in percentage points, paired by seed, with 95% intervals. Negative means the
shorter history did better.

| Scenario | `recent-56` minus `all-98` | `recent-28` minus `all-98` |
| --- | --- | --- |
| `steady` | +2.02 (+1.58 to +2.46), hurts | +4.90 (+4.37 to +5.44), hurts |
| `level-falls` | -10.01 (-10.32 to -9.70), helps | -14.69 (-15.15 to -14.22), helps |
| `level-rises` | -7.17 (-7.36 to -6.97), helps | -10.11 (-10.41 to -9.81), helps |
| `level-drops` | -12.59 (-12.91 to -12.27), helps | -32.56 (-33.13 to -31.99), helps |
| `response-weakens` | -0.61 (-0.85 to -0.36), helps | +0.61 (+0.26 to +0.96), hurts |
| `response-strengthens` | -0.52 (-0.98 to -0.06), helps | +2.21 (+1.59 to +2.82), hurts |
| `response-disappears` | -2.27 (-2.74 to -1.80), helps | -0.48 (-1.06 to +0.10), unclear |
| `response-appears` | -1.47 (-1.89 to -1.06), helps | -1.98 (-2.49 to -1.48), helps |
| `sparse-steady` | +4.93 (+3.99 to +5.87), hurts | +11.36 (+10.26 to +12.46), hurts |
| `sparse-falls` | -19.33 (-20.15 to -18.51), helps | -26.92 (-28.11 to -25.73), helps |

| Rule | Helps | Hurts | Unclear | `steady` | `sparse-steady` |
| --- | --- | --- | --- | --- | --- |
| `recent-56` | 8 | 0 | 0 | hurts | hurts |
| `recent-28` | 5 | 2 | 1 | hurts | hurts |

### Average test error, units per day

| Scenario | `all-98` | `recent-56` | `recent-28` |
| --- | --- | --- | --- |
| `steady` | 6.19 | 6.27 | 6.38 |
| `level-falls` | 8.17 | 7.21 | 6.90 |
| `level-rises` | 8.42 | 7.49 | 7.26 |
| `level-drops` | 9.75 | 8.21 | 6.35 |
| `response-weakens` | 6.30 | 6.28 | 6.34 |
| `response-strengthens` | 6.41 | 6.37 | 6.53 |
| `response-disappears` | 6.41 | 6.34 | 6.38 |
| `response-appears` | 6.54 | 6.50 | 6.46 |
| `sparse-steady` | 0.89 | 0.91 | 0.92 |
| `sparse-falls` | 1.19 | 1.07 | 1.02 |

### How often each rule chose the mean

| Scenario | `all-98` | `recent-56` | `recent-28` |
| --- | --- | --- | --- |
| `steady` | 11% | 21% | 35% |
| `level-falls` | 19% | 24% | 36% |
| `level-rises` | 17% | 21% | 34% |
| `level-drops` | 24% | 40% | 30% |
| `response-weakens` | 29% | 34% | 41% |
| `response-strengthens` | 5% | 10% | 20% |
| `response-disappears` | 48% | 78% | 60% |
| `response-appears` | 59% | 51% | 37% |
| `sparse-steady` | 13% | 25% | 38% |
| `sparse-falls` | 23% | 31% | 37% |

<!-- results:end -->

By the decision rule, `recent-56` falls under point 2 and `recent-28` under point 3.

## Reproduce

The [raw result](2026-12-recent-days.json) holds every run. From a clean checkout of the commit
above:

```sh
uv run --no-project --isolated --python 3.14 --with autopricing==0.1.0 \
  python -m benchmarks.recent --output benchmark-results/recent.json
```

CPython 3.11.13 and 3.14.6 gave the same tables. A separate NumPy program, written from the
protocol without the benchmark code or AutoPricing, rebuilt the data and matched every model
choice, contribution lost and price-response error.

## Limits

- The data is synthetic, and the size and timing of each change were chosen by hand. The count
  of six in eight is not an estimate of how often a shorter history helps on real data.
- The study does not show how to detect a change. It assumes you know of one. Trying several
  histories and keeping the one with the lowest test error would use up the test block.
- Each rule has its own history and validation length, so the study does not separate the two.
  Only 56 and 28 days were tried, on daily data.
- Seasonality, promotions and stockouts were not simulated. With seasonal demand, recent days
  may describe the wrong season.
