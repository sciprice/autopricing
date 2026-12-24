# Architecture

The initial implementation is a small, provisional Python package with no runtime
dependencies. The public Python API is exported from `autopricing`.

| Path | Responsibility |
| --- | --- |
| `src/autopricing/demand.py` | Observation validation, baseline fitting, chronological evaluation, and bounded scenario projections, one price at a time or as a batch |
| `tests/` | Contract tests for model selection, holdout isolation, scenario bounds, and invalid input |
| `benchmarks/` | Synthetic ground-truth scenarios, evaluation harness and result schema, outside the installed package |
| `examples/` | Reproducible workflow on generated data |
| `docs/` | Usage, evaluation protocol, and architecture |
| `pyproject.toml` and `uv.lock` | Package metadata and locked development dependencies |
| `docs/decisions/` | Architecture decision records |
| `.github/workflows/` | Pull request checks, documentation deployment and releases |

See [Extend AutoPricing](extending.md) to add a scenario or baseline, or to propose an
estimator. New estimators should fit from the training block and score against the same
holdout protocol and benchmark. Keep data loading and business policies outside model fitting.
Propose public API changes with a working example and a description of data assumptions.
