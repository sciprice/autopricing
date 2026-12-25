# Contributing to AutoPricing

AutoPricing is developed by SciPrice and licensed under the
[Apache License 2.0](LICENSE). Contributions are welcome. Use
[GitHub Issues](https://github.com/sciprice/autopricing/issues/new/choose) for bug
reports, design feedback and to discuss larger changes before you open a pull request.

By submitting a contribution, you agree that it is licensed under the Apache License 2.0,
as section 5 of the license describes. There is no contributor license agreement and no
copyright transfer. Submit only work you have the right to license, and do not include
proprietary, confidential or restricted data.

## Develop locally

Use Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```sh
uv sync --locked --group docs
uv run --locked ruff check src tests examples benchmarks
uv run --locked ruff format --check src tests examples benchmarks
uv run --locked mypy
uv run --locked pytest --cov
uv run --locked python examples/synthetic_demand.py
uv run --locked python -m benchmarks.run --seeds 5
uv run --locked python -m benchmarks.performance --sizes smoke --debug-single-value
uv run --locked --group docs mkdocs build --strict
uv build --no-build-isolation
uv run --locked twine check --strict dist/*
```

The build command uses the locked hatchling from the synced environment. A plain `uv build`
fetches the newest version that `pyproject.toml` allows.

Work on a feature branch and make small commits with a clear purpose. Open a draft pull
request early with the problem, proposed behavior, evidence, and any work still in
progress. Ask for review once the relevant checks pass and reproduction instructions are
in the pull request. Keep fixes, broad formatting changes, and dependency upgrades in
separate pull requests unless they belong to the same change.

To add a benchmark scenario or baseline, or to propose an estimator, follow
[Extend AutoPricing](docs/extending.md).

## Report a problem or propose a method

For a bug, provide a minimal synthetic or shareable reproduction, expected and observed
behavior, versions, and the command you ran. For a modeling change, provide the use case,
the baseline, the target and units, data provenance or generator and seed, split
boundaries, error metrics, and any known threats to validity. Report where a new method
underperforms. Document why a feature would be available at prediction time.

Use data you have permission to share. Remove credentials, personal information, and
confidential pricing from logs, examples, and reports. Follow the
[security policy](SECURITY.md) for vulnerabilities.
