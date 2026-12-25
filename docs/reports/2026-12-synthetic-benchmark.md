# Synthetic benchmark · December 2026

How well does AutoPricing 0.1.0 predict demand and support a price choice when the true
demand is known?

**Conclusion.** Check three things before you rely on AutoPricing: that demand is close to a
straight line in price, that prices varied for reasons unrelated to demand, and that it
selected the linear model. When all three held, choosing the price it projected as best
cost less than 1% of contribution in about 7 of 10 runs. When one failed, the median loss was
5% to 40%.

| Situation | What happened | What to do |
| --- | --- | --- |
| Straight-line demand, randomized prices | Usually close to the best price | Check which model was selected |
| Same, but AutoPricing selected the mean | Median loss of 13%, or 40% with sparse sales | Do not choose a price from projected contribution. Collect more price variation |
| Curved demand | The baselines had lower error in every comparable run | Compare with a constant-elasticity model |
| Prices that followed demand | Every method favored the highest price in every run, with a median loss of 13.5% | Run a price experiment |
| One price during training | AutoPricing could not learn a price response | Vary prices earlier in the history |

**Low test error did not mean a good price.** `linear-randomized` and `linear-confounded`
have the same true demand. When prices followed demand, AutoPricing's median test error fell
from 6.36 to 3.92 units, but its median contribution lost rose from 0.9% to 13.5%.

These results are synthetic. They cover five designed situations, one product at a time,
and do not predict results on real data. The [quickstart](../quickstart.md) has checks to run
on your own study.

## How to read the tables

- **Test error** is the mean absolute error on the final 14 days, in units per day.
  AutoPricing gives no prediction outside its fitted price range, so its test error can cover
  fewer days than the baselines'. Use the head-to-head counts to compare.
- **Price-response error** compares projected units with the true expected units at 21 prices,
  as a share of the true average.
- **Contribution lost** is how much less contribution the method's best-looking price earns
  than the best of those 21 prices. AutoPricing does not recommend prices. The benchmark
  makes this choice the same way for every method.
- Cells show the median, then the first and third quartiles in brackets. Lower is better.
- The second table in each scenario counts the runs, out of 100, in which AutoPricing had the
  lower or higher error. **Not comparable** means the methods predicted different test days.

The [benchmarks page](../benchmarks.md) defines the scenarios, methods and metrics. There is no
combined score.

<!-- results:start -->

## Provenance

| Item | Value |
| --- | --- |
| AutoPricing | 0.1.0 |
| Benchmark code | [61af942](https://github.com/sciprice/autopricing/commit/61af942d524e6ff4cebcfb0cad5716851afd519c), no local changes |
| Data | Synthetic, synthetic-v1 |
| Seeds | 0 to 99 (100 runs per scenario) |
| Price grid | 21 prices |
| Python | CPython 3.14.6 |
| Platform | macOS-27.2.1-arm64-arm-64bit-Mach-O |
| Run at | 2026-12-25T05:45:15+00:00 |

## Results by scenario

### linear-randomized

Linear demand with an unobserved demand shock. Prices are randomized independently of the shock.

AutoPricing selected: linear in 71, mean in 29 of 100 runs.

| Method | Test error, units | Price-response error | Contribution lost |
| --- | --- | --- | --- |
| `autopricing` | 6.36 (5.48 to 7.09) | 5.1% (3.2% to 15.3%) | 0.9% (0.2% to 12.5%) |
| `log-log-ols` | 6.22 (5.25 to 7.00) | 5.6% (4.0% to 7.4%) | 3.2% (3.0% to 3.3%) |
| `ppml` | 6.15 (5.24 to 7.01) | 4.4% (3.2% to 5.9%) | 3.2% (3.0% to 3.3%) |

| Measure | Against `log-log-ols` | Against `ppml` |
| --- | --- | --- |
| Test error | better in 38, worse in 37, not comparable in 25 | better in 37, worse in 38, not comparable in 25 |
| Price-response error | better in 59, worse in 41 | better in 49, worse in 51 |
| Contribution lost | better in 66, worse in 30, tied in 4 | better in 67, worse in 21, tied in 12 |

### linear-confounded

The same demand as linear-randomized, but the price setter raises prices when the unobserved demand shock is high.

AutoPricing selected: linear in 83, mean in 17 of 100 runs.

| Method | Test error, units | Price-response error | Contribution lost |
| --- | --- | --- | --- |
| `autopricing` | 3.92 (3.34 to 4.47) | 28.5% (26.0% to 30.0%) | 13.5% (12.2% to 14.4%) |
| `log-log-ols` | 3.87 (3.37 to 4.40) | 29.2% (27.6% to 31.0%) | 13.5% (12.2% to 14.4%) |
| `ppml` | 3.84 (3.31 to 4.40) | 28.9% (27.2% to 30.2%) | 13.5% (12.2% to 14.4%) |

| Measure | Against `log-log-ols` | Against `ppml` |
| --- | --- | --- |
| Test error | better in 34, worse in 43, not comparable in 23 | better in 36, worse in 41, not comparable in 23 |
| Price-response error | better in 85, worse in 15 | better in 64, worse in 36 |
| Contribution lost | tied in 100 | tied in 100 |

### constant-elasticity-randomized

Constant-elasticity demand (elasticity -2.5) with randomized prices over a wide range and no demand shock.

AutoPricing selected: linear in 100 of 100 runs.

| Method | Test error, units | Price-response error | Contribution lost |
| --- | --- | --- | --- |
| `autopricing` | 17.62 (15.06 to 19.87) | 30.2% (29.4% to 30.8%) | 11.4% (11.0% to 11.8%) |
| `log-log-ols` | 5.88 (5.00 to 6.96) | 2.1% (1.4% to 2.7%) | 0.0% (0.0% to 0.0%) |
| `ppml` | 5.54 (4.92 to 6.81) | 1.4% (1.1% to 2.0%) | 0.0% (0.0% to 0.0%) |

| Measure | Against `log-log-ols` | Against `ppml` |
| --- | --- | --- |
| Test error | worse in 80, not comparable in 20 | worse in 80, not comparable in 20 |
| Price-response error | worse in 100 | worse in 100 |
| Contribution lost | worse in 100 | worse in 100 |

### intermittent-randomized

Low-volume linear demand between 0.5 and 2 expected units per day, producing many zero-sale periods.

AutoPricing selected: linear in 71, mean in 29 of 100 runs.

| Method | Test error, units | Price-response error | Contribution lost |
| --- | --- | --- | --- |
| `autopricing` | 0.92 (0.80 to 1.05) | 12.2% (7.3% to 30.9%) | 1.5% (0.3% to 38.3%) |
| `log-log-ols` | 1.06 (0.96 to 1.22) | 41.2% (35.7% to 46.5%) | 39.6% (38.7% to 40.1%) |
| `ppml` | 0.91 (0.78 to 1.02) | 12.0% (10.2% to 15.1%) | 20.3% (19.0% to 38.9%) |

| Measure | Against `log-log-ols` | Against `ppml` |
| --- | --- | --- |
| Test error | better in 65, worse in 12, not comparable in 23 | better in 29, worse in 48, not comparable in 23 |
| Price-response error | better in 96, worse in 4 | better in 66, worse in 34 |
| Contribution lost | better in 67, tied in 33 | better in 67, worse in 14, tied in 19 |

### constant-training-price

Linear demand where all 84 training periods use one price. Validation and test periods are randomized between 9 and 11.

AutoPricing selected: mean in 100 of 100 runs.

| Method | Test error, units | Price-response error | Contribution lost |
| --- | --- | --- | --- |
| `autopricing` | 4.74 (4.02 to 5.39) | 8.0% (7.4% to 8.4%) | 4.8% (3.8% to 5.1%) |
| `log-log-ols` | 4.43 (3.81 to 5.09) | 3.1% (1.9% to 4.6%) | 0.5% (0.3% to 4.0%) |
| `ppml` | 4.36 (3.82 to 5.00) | 2.9% (1.7% to 4.6%) | 0.5% (0.4% to 4.1%) |

| Measure | Against `log-log-ols` | Against `ppml` |
| --- | --- | --- |
| Test error | better in 3, worse in 20, not comparable in 77 | better in 3, worse in 20, not comparable in 77 |
| Price-response error | better in 5, worse in 95 | better in 3, worse in 97 |
| Contribution lost | worse in 65, tied in 35 | worse in 63, tied in 37 |

### When AutoPricing selects the mean

| Scenario | Selected model | Runs | Median contribution lost |
| --- | --- | --- | --- |
| `linear-randomized` | linear | 71 | 0.4% |
| `linear-randomized` | mean | 29 | 12.8% |
| `linear-confounded` | linear | 83 | 13.5% |
| `linear-confounded` | mean | 17 | 13.2% |
| `constant-elasticity-randomized` | linear | 100 | 11.4% |
| `intermittent-randomized` | linear | 71 | 0.5% |
| `intermittent-randomized` | mean | 29 | 39.6% |
| `constant-training-price` | mean | 100 | 4.8% |

<!-- results:end -->

The mean model projects the same units at every price, so the highest price always looks
best. With randomized prices and straight-line demand, that made the loss far larger than
when the linear model was selected.

## Reproduce

The [raw result](2026-12-synthetic-benchmark.json) holds every run, including the hash of each
generated series. From a clean checkout of the commit above:

```sh
uv run --no-project --isolated --python 3.14 --with autopricing==0.1.0 \
  python -m benchmarks.run --seeds 100 --output benchmark-results/synthetic.json
```

This installs AutoPricing from PyPI, so it tests the package that users get. CPython 3.12.2,
3.13.9 and 3.14.6 gave identical results. 3.11.13 differed only by rounding in the last
digits, with the same selected models and head-to-head counts.

## Limits

- The seeds, scenarios, methods and price grid were fixed before this run. An
  earlier run with seeds 0 to 19 had already been examined, so those 20 seeds are not new
  evidence.
- The baselines assume constant elasticity, which is the true curve in one scenario and wrong
  in the others.
- In `constant-training-price`, the baselines also learn from the validation days, when prices
  vary. AutoPricing decides which models are eligible from the training days alone.
- The counts describe these runs. They are not significance tests.
