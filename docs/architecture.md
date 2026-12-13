# Architecture

The initial implementation is a small, provisional Python package with no runtime
dependencies. The public Python API is exported from `autopricing`.

| Path | Responsibility |
| --- | --- |
| `src/autopricing/demand.py` | Observation validation, baseline fitting, chronological evaluation, and bounded scenario projections |
| `tests/` | Contract tests for model selection, holdout isolation, scenario bounds, and invalid input |
| `examples/` | Reproducible workflow on generated data |
| `docs/` | Usage, evaluation protocol, and architecture |
| `pyproject.toml` and `uv.lock` | Package metadata and locked development dependencies |
| `.github/workflows/` | Pull request checks and manual documentation deployment workflow |

New estimators should fit from the training block and score against the same holdout
protocol and benchmark. Keep data loading and business policies outside model fitting.
Propose public API changes with a working example and a description of data assumptions.
