# Validation length when demand drifts · December 2026

Does a longer validation block still help when demand changes over time?

**Conclusion.** Usually, but not when price comes to matter less. Validating on 56 days
instead of 14 lost less contribution in four of the eight kinds of change, lost more in three
and made no clear difference in one. The advice to use a longer block stays, with exceptions.
One more harmful case would have withdrawn it.

| Kind of change | Effect of the longer block on contribution lost |
| --- | --- |
| Demand falls gradually | Helps: 1.0 points less |
| Demand drops suddenly | Helps: 1.5 points less |
| Price matters more over time | Helps: 2.1 points less |
| Sparse demand falls gradually | Helps: 2.9 points less |
| Price starts to matter suddenly | No clear difference |
| Demand rises gradually | Hurts slightly: 0.2 points more |
| Price matters less over time | Hurts: 1.3 points more |
| Price suddenly stops mattering | Hurts: 4.1 points more, about double the loss |

**What to do.** Use the longer block unless you have reason to think customers now react less
to price than they did earlier in your history. In that case, use a short validation block that
covers only recent days.

**A longer block does not solve drift.** AutoPricing fits its final model on the whole history
before the test block, so it describes average past demand. When demand fell gradually, the
price-response error was 29%, against 5% to 7% with steady demand, whichever block was used.

`rolling-4x14` beat `single-56` in three of the eight and lost in two, so it is still not
proposed for the package.

## Protocol

This section was [committed before the evaluation ran](https://github.com/sciprice/autopricing/commit/d10e065).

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

<!-- results:start -->

## Provenance

| Item | Value |
| --- | --- |
| AutoPricing | 0.1.0 |
| Benchmark code | [4b742bb](https://github.com/sciprice/autopricing/commit/4b742bbb0ec9d918c5105f11739a8bc164d3aeb6), no local changes |
| Data | Synthetic, synthetic-drift-v1 |
| Seeds | 600 to 1099 (500 runs per scenario) |
| Price grid | 21 prices |
| Python | CPython 3.14.6 |
| Platform | macOS-27.2.1-arm64-arm-64bit-Mach-O |
| Run at | 2026-12-25T14:54:29+00:00 |

## Results

### Do the four origins agree?

| Scenario | All chose linear | Split | All chose the mean | Linear, by origin |
| --- | --- | --- | --- | --- |
| `steady` | 31% | 69% | 0% | 77%, 76%, 71%, 73% |
| `level-falls` | 24% | 76% | 0% | 73%, 73%, 69%, 71% |
| `level-rises` | 28% | 71% | 0% | 75%, 74%, 72%, 68% |
| `level-drops` | 16% | 84% | 0% | 71%, 73%, 57%, 62% |
| `response-weakens` | 15% | 85% | 0% | 70%, 68%, 62%, 59% |
| `response-strengthens` | 46% | 54% | 0% | 75%, 81%, 87%, 88% |
| `response-disappears` | 3% | 95% | 1% | 77%, 76%, 28%, 28% |
| `response-appears` | 6% | 88% | 6% | 42%, 46%, 48%, 65% |
| `sparse-steady` | 31% | 68% | 1% | 76%, 68%, 75%, 74% |
| `sparse-falls` | 24% | 76% | 1% | 71%, 72%, 67%, 69% |

### How often each rule chose the mean

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `steady` | 27% | 11% | 10% |
| `level-falls` | 29% | 19% | 14% |
| `level-rises` | 32% | 18% | 12% |
| `level-drops` | 38% | 21% | 21% |
| `response-weakens` | 41% | 27% | 20% |
| `response-strengthens` | 12% | 5% | 3% |
| `response-disappears` | 72% | 47% | 46% |
| `response-appears` | 35% | 58% | 58% |
| `sparse-steady` | 26% | 17% | 13% |
| `sparse-falls` | 31% | 19% | 20% |

### Average contribution lost

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `steady` | 4.35% | 2.42% | 2.27% |
| `level-falls` | 5.59% | 4.62% | 4.31% |
| `level-rises` | 1.77% | 1.95% | 1.98% |
| `level-drops` | 7.99% | 6.50% | 6.37% |
| `response-weakens` | 4.77% | 6.12% | 6.70% |
| `response-strengthens` | 10.35% | 8.22% | 7.91% |
| `response-disappears` | 4.23% | 8.33% | 8.77% |
| `response-appears` | 12.22% | 12.28% | 12.18% |
| `sparse-steady` | 11.30% | 7.65% | 6.39% |
| `sparse-falls` | 17.85% | 14.94% | 14.71% |

Differences in percentage points, paired by seed, with 95% intervals.
Negative means the first rule lost less.

| Scenario | `single-56` minus `single-14` | `rolling-4x14` minus `single-14` | `rolling-4x14` minus `single-56` |
| --- | --- | --- | --- |
| `steady` | -1.94 (-2.44 to -1.44) | -2.08 (-2.57 to -1.58) | -0.14 (-0.32 to +0.03) |
| `level-falls` | -0.97 (-1.35 to -0.59) | -1.28 (-1.63 to -0.94) | -0.31 (-0.50 to -0.12) |
| `level-rises` | +0.18 (+0.10 to +0.25) | +0.21 (+0.13 to +0.29) | +0.03 (-0.00 to +0.07) |
| `level-drops` | -1.49 (-1.90 to -1.08) | -1.62 (-2.02 to -1.22) | -0.13 (-0.28 to +0.03) |
| `response-weakens` | +1.35 (+0.92 to +1.78) | +1.93 (+1.51 to +2.35) | +0.58 (+0.38 to +0.78) |
| `response-strengthens` | -2.13 (-2.95 to -1.31) | -2.45 (-3.23 to -1.67) | -0.32 (-0.62 to -0.01) |
| `response-disappears` | +4.10 (+3.19 to +5.02) | +4.54 (+3.62 to +5.47) | +0.44 (+0.02 to +0.86) |
| `response-appears` | +0.06 (-0.01 to +0.12) | -0.04 (-0.09 to +0.01) | -0.09 (-0.17 to -0.02) |
| `sparse-steady` | -3.65 (-5.26 to -2.05) | -4.91 (-6.39 to -3.42) | -1.26 (-2.14 to -0.37) |
| `sparse-falls` | -2.91 (-3.97 to -1.85) | -3.14 (-4.17 to -2.12) | -0.23 (-0.68 to +0.23) |

### Average price-response error

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `steady` | 7.33% | 5.45% | 5.31% |
| `level-falls` | 29.42% | 29.38% | 29.39% |
| `level-rises` | 19.15% | 19.16% | 19.15% |
| `level-drops` | 42.95% | 42.95% | 42.95% |
| `response-weakens` | 8.81% | 8.93% | 8.90% |
| `response-strengthens` | 10.05% | 9.00% | 8.78% |
| `response-disappears` | 5.55% | 8.00% | 8.18% |
| `response-appears` | 12.09% | 13.21% | 13.03% |
| `sparse-steady` | 15.72% | 13.73% | 12.80% |
| `sparse-falls` | 56.52% | 56.53% | 56.53% |

### Average test error, units per day

| Scenario | `single-14` | `single-56` | `rolling-4x14` |
| --- | --- | --- | --- |
| `steady` | 6.37 | 6.30 | 6.30 |
| `level-falls` | 8.23 | 8.16 | 8.15 |
| `level-rises` | 8.30 | 8.22 | 8.20 |
| `level-drops` | 10.04 | 9.97 | 9.98 |
| `response-weakens` | 6.41 | 6.39 | 6.39 |
| `response-strengthens` | 6.52 | 6.44 | 6.42 |
| `response-disappears` | 6.34 | 6.42 | 6.43 |
| `response-appears` | 6.54 | 6.62 | 6.61 |
| `sparse-steady` | 0.90 | 0.90 | 0.89 |
| `sparse-falls` | 1.18 | 1.18 | 1.18 |

### Contribution lost by each model, whichever was chosen

| Scenario | Mean model, average | Linear model, average | Linear model, median |
| --- | --- | --- | --- |
| `steady` | 12.81% | 1.27% | 0.42% |
| `level-falls` | 11.34% | 3.61% | 1.65% |
| `level-rises` | 0.64% | 1.99% | 1.25% |
| `level-drops` | 12.84% | 5.57% | 3.72% |
| `response-weakens` | 0.00% | 7.79% | 8.27% |
| `response-strengthens` | 33.35% | 7.45% | 4.02% |
| `response-disappears` | 0.00% | 13.26% | 13.83% |
| `response-appears` | 12.80% | 12.18% | 12.82% |
| `sparse-steady` | 39.11% | 1.95% | 0.50% |
| `sparse-falls` | 33.15% | 12.18% | 6.87% |

<!-- results:end -->

## Reproduce

The [raw result](2026-12-demand-drift.json) holds every run. From a clean checkout of the
commit above:

```sh
uv run --no-project --isolated --python 3.14 --with autopricing==0.1.0 \
  python -m benchmarks.drift --output benchmark-results/drift.json
```

CPython 3.11.13 and 3.14.6 made the same choice in every run and gave the same tables. A
separate NumPy program, written from the protocol without the benchmark code, rebuilt the data
and matched every choice and interval.

## Limits

- The data is synthetic, and the size and timing of each change were chosen by hand. The count
  of four against three depends on which changes were included. It is not an estimate of how
  often the longer block helps on real data.
- In `response-weakens` and `response-disappears`, the highest price is best by the test days.
  The mean model always favors the highest price, so choosing it paid off there even though
  price still mattered in `response-weakens`.
- Only blocks of 14 and 56 days were compared. A block between them was not tested. The
  [recent days report](2026-12-recent-days.md) tests fitting on fewer days.
- Seasonality, promotions and stockouts were not simulated.
