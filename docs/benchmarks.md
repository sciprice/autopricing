# Benchmarks

SciPrice benchmarks evaluate AutoPricing against documented, reproducible evidence.
This page describes the protocol and the current implementation status. No benchmark
results are published yet. Published results will name the commit, environment and
command that produced them.

## Principles

- **Separate questions get separate metrics.** Predictive accuracy, response to a price
  change, decision quality, robustness and computational performance are reported
  separately. There is no combined score or ranking.
- **Ground truth before claims.** Synthetic scenarios state their data-generating
  process, so the expected units at any offered price are known exactly.
- **Failure cases are part of the suite.** Scenarios include misspecified demand and
  confounded prices, where a price-only model should not recover the price response.
- **The harness checks the library.** It recomputes the mean benchmark and, when every
  test price lies inside the fitted range, the reported test error. A mismatch stops the
  run instead of producing a number.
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

## Metrics

| Family | Metric | Definition |
| --- | --- | --- |
| Predictive | `test_mae` | AutoPricing's reported mean absolute error on the test block, in units per period |
| Predictive | `mean_benchmark_mae` | Error of the mean of the fitting block, recomputed by the harness |
| Predictive | `oracle_mae` | Error of the true expected units at the offered test prices |
| Predictive | `test_wape`, `oracle_wape` | Sum of absolute errors divided by test units. Undefined when no units sold |
| Price response | `response_mae` | Mean absolute difference between projected and true expected units on a grid of 21 prices spanning the fitted range |
| Price response | `response_relative_error` | `response_mae` divided by the mean true expected units on the grid |
| Decision | `grid_regret` | True contribution at the best grid price minus true contribution at the grid price with the highest projected contribution |
| Decision | `grid_relative_regret` | `grid_regret` divided by the best true contribution. Undefined when that is not positive |

The decision metric is the harness's own argmax over `DemandStudy.scenarios`, with ties
resolved to the lowest price. AutoPricing does not recommend prices. The grid stays
within the fitted range, so regret does not account for better prices outside it.

`oracle_mae` is a reference, not a lower bound. When prices respond to an unobserved
shock, a model can predict sales better than the interventional truth because price
carries information about the shock. This is expected in `linear-confounded` and shows
why predictive accuracy cannot validate a pricing decision.

Results report the median and quartiles across seeds. RMSE is not reported yet because
the public API exposes predictions only inside the fitted price range.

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
| Real-world datasets | Under review for licensing and suitability |
| Elasticity and optimization benchmarks | Waiting for the corresponding AutoPricing functionality |
| Computational performance | Local pyperf suite implemented. No results are published yet |
| Python and Rust comparisons | Planned only if profiling identifies a justified native kernel |

The [tooling decision](decisions/0001-benchmark-infrastructure.md) explains the choice
of tools, and the [roadmap](https://github.com/sciprice/autopricing/blob/main/ROADMAP.md)
tracks the remaining work.
