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
| `datasets/catalog.yml` | Real-world datasets considered, with terms, limitations and how to get them |
| `datasets/acquire.py` | Download of datasets that the catalog allows, with pinned hashes |
| `datasets/online_retail.py` | Order lines of UCI Online Retail II to daily series |
| `online_retail.py` | Comparison of predictions on those real sales |
| `synthetic.py` | Seeded data-generating processes with known expected units |
| `methods.py` | Method interface, AutoPricing adapter and independent baselines |
| `evaluate.py` | Harness-owned splits, integrity checks, metrics, comparisons and summaries |
| `report.py` | Tables of a published report, rendered from its raw JSON result |
| `drift.py` | The same comparison when demand changes over time |
| `recent.py` | Whole history against only the most recent days, on the same changing demand |
| `rolling.py` | Comparison of model selection over one or several origins |
| `run.py` | Command line, environment capture, JSON and CSV output |
| `workloads.py` | Computational workloads with untimed, cached setup |
| `kernels.py` | Alternative computation strategies with parity to the public API |
| `performance.py` | pyperf suite over the workloads and, with `--suite kernels`, the kernels |
| `profiling.py` | cProfile summaries of the workloads |
| `schemas/result.schema.json` | Result format, version 2 |
| `schemas/dataset-catalog.schema.json` | Dataset catalog format and download rules |
| `tests/` | Reproducibility, ground-truth, harness and workload tests |

No real-world dataset is stored here. Published results on real sales hold errors by product
and block, and no order or customer. Do not commit generated results, except the raw
result of a published report in `docs/reports/`. To add a scenario or a baseline, follow [Extend AutoPricing](../docs/extending.md).
