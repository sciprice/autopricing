# Benchmarks

SciPrice benchmarks evaluate AutoPricing against documented, reproducible evidence.
This page describes the protocol and the current implementation status. The
[December 2026 synthetic benchmark](reports/2026-12-synthetic-benchmark.md) has the latest
results. Every published result names the commit, environment and command that produced it,
and links to the raw data.

## Principles

- **Separate questions get separate metrics.** Predictive accuracy, response to a price
  change, decision quality, robustness and computational performance are reported
  separately. There is no combined score or ranking.
- **Ground truth before claims.** Synthetic scenarios state their data-generating
  process, so the expected units at any offered price are known exactly.
- **Failure cases are part of the suite.** Scenarios include misspecified demand and
  confounded prices, where a price-only model should not recover the price response.
- **The harness owns the split and the scoring.** Every method, AutoPricing included,
  sees only the history block and answers the harness's prediction requests. The harness
  computes every metric the same way for each method.
- **Abstention is reported, not hidden.** A method may decline to predict at some test
  prices. The harness records which periods were covered and scores only those.
- **The harness checks the library.** It recomputes the mean benchmark and, when every
  test price lies inside the fitted range, the reported test error. It checks that
  AutoPricing's fitted price range matches the history. It also checks that a fit
  without the test block equals the official fit, which detects leakage on every run. A
  mismatch stops the run instead of producing a number.
- **Benchmarks use the public API only.** They live in `benchmarks/`, outside the
  installed package.

## Synthetic demand suite

Each scenario generates 112 daily periods of Poisson unit counts for one product. The
last 14 periods are the test block, and the previous 14 are the validation block passed
to `fit_demand`. The harness uses only `random.Random.random`, whose sequence Python
guarantees for a given seed across versions. Each run records the SHA-256 hash of the
generated series.

| Scenario | Category | Demand and prices | What it probes |
| --- | --- | --- | --- |
| `linear-randomized` | demand | Linear demand, unobserved shock, randomized prices | A well-specified case for the linear baseline |
| `linear-confounded` | causal | Same demand, prices rise with the shock | Accurate prediction without a correct price response |
| `constant-elasticity-randomized` | demand | Elasticity −2.5, wide randomized prices | Misspecified curvature |
| `intermittent-randomized` | demand | 0.5 to 2 expected units per day | Sparse counts with many zero-sale days |
| `constant-training-price` | robustness | One price throughout training | Abstaining from an unidentified price response |

Parameters are recorded in each result under `data_generating_process`. The unobserved
shock is uniform with mean zero and unit variance. It is bounded so that Poisson rates
stay positive, which keeps the ground truth equal to E[units | do(price)].

## Methods

| Method | Kind | Estimator | Zero-unit periods | Outside the history price range |
| --- | --- | --- | --- | --- |
| `autopricing` | System under test | Mean or linear OLS of units on price, selected on validation MAE and refitted on the history | Kept | Abstains |
| `log-log-ols` | Baseline | OLS of log units on log price over the history, with Duan's smearing retransformation | Dropped and counted | Predicts |
| `ppml` | Baseline | Poisson pseudo-maximum likelihood of units on log price over the history | Kept | Predicts |

AutoPricing is fitted through its public API. `fit_demand` always reserves a final test
block, so the harness appends one zero-unit period after the history and reserves that.
Every run checks that this fit equals the official full-series fit.

`log-log-ols` assumes constant elasticity: expected units equal A × price^b. Zero-unit
periods cannot enter the logarithm. They are dropped, so the fit describes demand given
a sale and overstates expected units when zeros are frequent. The method needs
log-scale errors independent of price. Under Poisson counts that fails, and log-log OLS
is then inconsistent for the elasticity even without zeros (Santos Silva and Tenreyro,
2006).

`ppml` fits the same constant-elasticity curve by Poisson pseudo-maximum likelihood and
keeps zero-unit periods. It needs only the expected units to follow A × price^b; units
need not be Poisson (Gourieroux, Monfort and Trognon, 1984). Estimates exist when positive
units occur at two or more prices, or at one price with zero-unit periods both below and
above it; otherwise the likelihood keeps rising as the elasticity diverges, and the method
declines to fit (Santos Silva and Tenreyro, 2010). It is solved by Newton's method with
step halving, after dividing units by their maximum so that any scale of units fits.
Floating point limits its precision when units span many orders of magnitude or prices
barely vary.

Both methods fit price alone. Their projections are associational, and neither
identifies the price response when prices respond to demand, as in `linear-confounded`.
Results are synthetic.

## Metrics

| Family | Metric | Definition |
| --- | --- | --- |
| Predictive | `test_mae` | AutoPricing's reported mean absolute error on the test block, in units per period |
| Predictive | `mean_benchmark_mae` | Error of the mean of the fitting block, recomputed by the harness |
| Predictive | `oracle_mae` | Error of the true expected units at the offered test prices |
| Predictive | `test_wape`, `oracle_wape` | Sum of absolute errors divided by test units. Undefined when no units sold |
| Price response | `response_mae` | Mean absolute difference between projected and true expected units on a grid of 21 prices spanning the history price range |
| Price response | `response_relative_error` | `response_mae` divided by the mean true expected units on the grid |
| Decision | `grid_regret` | True contribution at the best grid price minus true contribution at the grid price with the highest projected contribution |
| Decision | `grid_relative_regret` | `grid_regret` divided by the best true contribution. Undefined when that is not positive |

The decision metric is the harness's own argmax of (price − unit cost) × predicted units
on the grid, with ties resolved to the lowest price, applied identically to every
method. AutoPricing does not recommend prices. The grid spans the history price range,
which the harness checks equals AutoPricing's fitted range, so regret does not account
for better prices outside it.

`oracle_mae` is a reference, not a lower bound. When prices respond to an unobserved
shock, a model can predict sales better than the interventional truth because price
carries information about the shock. This is expected in `linear-confounded` and shows
why predictive accuracy cannot validate a pricing decision.

Each run also scores every method with the same definitions, under `methods`:
`test_mae`, `test_wape`, `covered_mean_benchmark_mae`, `covered_oracle_mae`,
`response_mae`, `response_relative_error`, `grid_regret` and `grid_relative_regret`.
Test metrics use only the periods the method predicted. The mean-benchmark and oracle
references are computed over that same subset. The top-level `test_mae` remains
AutoPricing's own report.

Each scenario summary counts, for each baseline and for `test_mae`, `response_mae` and
`grid_regret`, the runs in which each method had the lower error. A `test_mae` pair
counts only when both methods covered the same periods. Other runs are counted as
unpaired. These counts are never combined across metrics, families or scenarios.

Results report the median and quartiles across seeds. RMSE remains out of scope.

## Run the suite

```sh
uv sync --locked
uv run --locked python -m benchmarks.run --list
uv run --locked python -m benchmarks.run --seeds 20 \
  --output benchmark-results/synthetic.json --csv benchmark-results/synthetic.csv
```

The JSON output follows
[`benchmarks/schemas/result.schema.json`](https://github.com/sciprice/autopricing/blob/main/benchmarks/schemas/result.schema.json)
and records the commit, whether the working tree had local changes, the Python version
and platform, seeds and configuration. The CSV output has one row per scenario and seed.

Version 2 of the format adds `configuration.methods` and a `methods` record per run, plus
`methods` and `comparisons` in each scenario summary. Every version 1 field keeps its
meaning and values. The CSV keeps the version 1 columns first and adds columns prefixed
with each method name.

## Computational performance

The performance suite uses [pyperf](https://pyperf.readthedocs.io/). pyperf runs each
benchmark in 20 worker processes by default, discards a warmup value in each, and
stores every timed value with the Python build, CPU and system metadata. The suite
times five operations on seeded `linear-randomized` data:

| Benchmark | Sizes | What is timed |
| --- | --- | --- |
| `observations/<periods>` | 112, 1,000, 10,000 and 100,000 periods | Validating raw tuples into `Observation` objects |
| `fit_demand/<periods>` | 112, 1,000, 10,000 and 100,000 periods | Splitting, fitting both baselines, selecting and refitting, with 14 validation and 14 test periods |
| `scenarios/<candidates>` | 21, 1,000 and 100,000 prices | Projecting contribution for evenly spaced prices, from a study fitted on 1,000 periods |
| `scenario_batch/<candidates>` | 21, 1,000 and 100,000 prices | The same projections through `DemandStudy.scenario_batch` |
| `portfolio/<products>` | 100 and 1,000 products | Fitting 112 periods and projecting 21 prices for each product, with seed *i* for product *i* |

`--suite kernels` (or `--suite all` for both) times computation strategies for the same arithmetic:
the public API path, plain lists, NumPy arrays, and NumPy including conversion from
rows. Their parity with the public API is tested. `python -m benchmarks.profiling`
prints cProfile summaries of the workloads. See the
[December 2026 profiling report](reports/2026-12-profiling.md).

Data generation and fitting the shared study happen before timing. Each worker runs
in a single thread. Result files replace pyperf's hostname and interpreter path with
`not recorded` so they can be shared.

```sh
uv run --locked python -m benchmarks.performance -o benchmark-results/performance.json
uv run --locked python -m pyperf stats benchmark-results/performance.json
uv run --locked python -m pyperf compare_to before.json after.json --table
uv run --locked python -m pyperf command -- python -c "import autopricing"
```

The last command measures import time, which is the main cold-start cost. Report
medians with dispersion, the hardware and Python build, and whether the machine was
otherwise idle. Compare results only from the same machine and Python build. Tests
and CI run the suite with `--sizes smoke --debug-single-value`, which checks that every
benchmark executes. Those timings are not evidence of performance.

## Status and roadmap

| Area | Status |
| --- | --- |
| Synthetic demand, causal and robustness scenarios | Implemented for the current baselines |
| Independent baselines | Log-log OLS and Poisson pseudo-maximum likelihood implemented with the standard library. [Results published](reports/2026-12-synthetic-benchmark.md) |
| Model selection over several origins | Implemented for synthetic data. [Results published](reports/2026-12-selection-stability.md) |
| Demand that changes over time | Implemented for the choice of [validation length](reports/2026-12-demand-drift.md) and [history length](reports/2026-12-recent-days.md) |
| Real-world datasets | [First benchmark on real sales published](reports/2026-12-online-retail.md). [Terms and suitability of others reviewed](datasets.md) |
| Elasticity and optimization benchmarks | Waiting for the corresponding AutoPricing functionality |
| Computational performance | Local pyperf suite implemented. No results are published yet |
| Python and Rust comparisons | Planned only if profiling identifies a justified native kernel |

The [tooling decision](decisions/0001-benchmark-infrastructure.md) explains the choice
of tools, and the [roadmap](https://github.com/sciprice/autopricing/blob/main/ROADMAP.md)
tracks the remaining work.
