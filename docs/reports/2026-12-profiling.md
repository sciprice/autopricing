# Profiling report · December 2026

Roadmap task B2. Where does AutoPricing spend computation time, and does any of it
justify native code?

**Conclusion.** No current operation justifies a native kernel. Time goes into
creating and traversing Python objects, not into arithmetic. When inputs are
`Observation` rows, NumPy spends most of its time converting them, so a Rust kernel
fed the same rows would face the same cost. Large speedups appear only when data
are already columnar. The next performance lever is therefore a pure-Python batch API
that accepts and returns arrays (task B3), not Rust.

## Setup

| Item | Value |
| --- | --- |
| Code | Commit 730a0ac with this branch's benchmark changes, uncommitted at measurement time |
| Hardware | Apple M4 Pro, 14 cores, 24 GiB, macOS 27.2.1 |
| Python | Homebrew CPython 3.14.6, LTO and PGO build, single thread |
| Tools | pyperf 2.11.0 (20 processes × 3 values), cProfile, NumPy 2.5.5 |
| Data | Seeded `linear-randomized` synthetic series. See [benchmarks](../benchmarks.md) |
| Load | Not idle. Load average rose from about 5 to 18 from other applications during the run |

Medians and median absolute deviations (MAD) were stable. Upper percentiles were
inflated by background load for several benchmarks, so only medians are compared
below. Treat the ratios as indicative until repeated on an idle machine.

```sh
uv run --locked python -m benchmarks.performance --suite all -o benchmark-results/profiling-all.json
uv run --locked python -m benchmarks.profiling
```

## Representative workloads

| Workload | Median | Per item |
| --- | --- | --- |
| `fit_demand`, 112 daily periods | 28.9 µs | 258 ns per period |
| `fit_demand`, 100,000 periods | 17.9 ms | 179 ns per period |
| `scenarios`, 21 prices | 5.7 µs | 271 ns per price |
| `scenarios`, 100,000 prices | 33.8 ms | 338 ns per price |
| Validating 100,000 `Observation` rows | 31.7 ms | 317 ns per row |
| Portfolio of 1,000 products, each fitted on 112 periods with 21 projected prices | 42.1 ms | 42 µs per product |

Pricing 1,000 independent products end to end takes about 42 ms. That is not a
bottleneck for any workload AutoPricing currently supports.

## Where time goes

cProfile adds overhead to each Python call, so it shows proportions, not absolute cost.

- **`fit_demand`.** The work is several Python-level passes over the rows. These
  include the date-order check, means through `statistics.fmean` over generators,
  list building for `linear_regression`, the constant-price check, mean absolute errors
  through `predict` per row, and separate `min` and `max` passes over prices.
  `math.fsum` and `math.sumprod` are fast C loops. Generator and attribute access
  overhead feeds them.
- **`scenarios`.** For 100,000 prices, about 45% of the time is the loop itself, with
  per-price bounds and finiteness checks. Another 22% is creating `Scenario` objects,
  23% is `predict`, and the remainder is the contribution finiteness check and list appends.
- **Observation validation.** About two thirds of the time is dataclass construction,
  including the `__post_init__` checks.

## Strategy comparison

The [kernel suite](https://github.com/sciprice/autopricing/blob/main/benchmarks/kernels.py)
computes the same quantities four ways. Projection results are bitwise identical to
the public API. Means and regression coefficients agree within 1e-12 and 1e-9 relative
tolerance. Medians for 100,000 items:

| Operation | Public API path | Python lists | NumPy, prepared arrays | NumPy, including conversion |
| --- | --- | --- | --- | --- |
| Project units and contribution | 32.6 ms | 7.6 ms (4.3×) | 0.11 ms (300×) | 1.0 ms from a tuple of prices (32×) |
| Mean units | 2.47 ms | 0.44 ms (5.6×) | 0.013 ms (190×) | 2.20 ms from `Observation` rows (1.1×) |
| Least squares | 6.16 ms | 4.76 ms (1.3×) | 0.062 ms (99×) | 4.19 ms from `Observation` rows (1.5×) |

Ratios are relative to the public API path.

- Most of the scenario projection cost is per-item objects and checks. Projecting
  into lists with one bounds check per batch is 4.3 times faster in pure Python.
- Arithmetic on prepared arrays is two to three orders of magnitude faster. That is
  the ceiling a vectorized or native kernel could reach.
- Converting `Observation` rows to arrays costs about as much as the current
  computation. Any accelerated backend that accepts rows, including Rust through
  PyO3, pays this conversion before computing. That caps the gain for the mean
  and least-squares steps of `fit_demand` at about 1.1 to 1.5 times.

## Implications

1. **No native kernel now.** The criteria in
   [decision 0002](../decisions/0002-native-acceleration-strategy.md) are not met.
   No representative workload is slow, and the costly part is Python object
   handling, which native code cannot avoid behind the current API.
2. **Design a columnar batch API first (B3).** For example, `fit_demand` could accept
   price and unit sequences, and projections could return arrays for many prices or
   products in one call. It would need validation per batch, not per object, and a
   pure-Python reference. The comparison above suggests 4× without new dependencies.
   NumPy-level gains appear only if array inputs are allowed. Both are public API
   decisions.
3. **Optional pure-Python cleanup.** Computing price and unit lists once and passing
   lists to `fmean` would remove generator overhead inside `fit_demand`. That gains
   about 5× on the mean step alone. Absolute times are already small, so this is
   low priority. It must keep results identical.
4. **When to revisit Rust.** Revisit when a supported workload has inner loops that
   do not vectorize, takes more than about one second on representative inputs, and
   already uses columnar data. Examples include constrained discrete price search
   across a portfolio, bootstrap intervals and Monte Carlo simulation. None exists
   yet.

## Limitations

- Results come from one machine under background load. They are not CI measurements.
- The 1,000-period scenario study selects the mean model. Projection cost does not
  depend on the selected model. The kernel suite uses the first seed that selects
  the linear model, so its parity checks exercise a nonzero slope.
- NumPy is a development dependency for this comparison only. AutoPricing still has
  no runtime dependencies.
