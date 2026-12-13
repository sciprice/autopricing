# SciPrice benchmarks

Reproducible benchmarks for AutoPricing. The protocol, scenarios and metrics are
described in [docs/benchmarks.md](../docs/benchmarks.md), and the tooling decision in
[docs/decisions/0001-benchmark-infrastructure.md](../docs/decisions/0001-benchmark-infrastructure.md).

```sh
uv run --locked python -m benchmarks.run --list
uv run --locked python -m benchmarks.run --seeds 20 --output benchmark-results/synthetic.json
uv run --locked python -m benchmarks.performance -o benchmark-results/performance.json
uv run --locked pytest benchmarks/tests
```

| Path | Responsibility |
| --- | --- |
| `synthetic.py` | Seeded data-generating processes with known expected units |
| `methods.py` | Method interface, AutoPricing adapter and independent baselines |
| `evaluate.py` | Harness-owned splits, integrity checks, metrics, comparisons and summaries |
| `run.py` | Command line, environment capture, JSON and CSV output |
| `workloads.py` | Computational workloads with untimed, cached setup |
| `kernels.py` | Alternative computation strategies with parity to the public API |
| `performance.py` | pyperf suite over the workloads and, with `--suite kernels`, the kernels |
| `profiling.py` | cProfile summaries of the workloads |
| `schemas/result.schema.json` | Result format, version 2 |
| `tests/` | Reproducibility, ground-truth, harness and workload tests |

Results contain synthetic data only. Do not commit generated results. Add a scenario
by defining its demand, price rule, expected behavior and a test of that behavior. Add a
method by implementing `Method` in `methods.py`: fit on the history only, raise
`MethodRejected` rather than `ValueError` when the data cannot identify it, register it
in `BASELINES` and test it against hand calculations.
