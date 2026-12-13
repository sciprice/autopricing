"""Evaluate the public AutoPricing workflow against synthetic ground truth.

The harness owns the data and the scoring references. It recomputes what it can
independently and stops with ``HarnessError`` when AutoPricing's reported values
disagree with that recomputation, because a silent mismatch would invalidate the
benchmark rather than describe model quality.

Metric families are kept separate:

* predictive: error on the untouched final block at the prices actually offered;
* price response: projected units against E[units | do(price)] on a price grid;
* decision: regret of the harness's argmax over ``DemandStudy.scenarios`` on that grid.
"""

from __future__ import annotations

from collections import Counter
from math import isclose
from statistics import fmean, quantiles

from autopricing import fit_demand
from benchmarks.synthetic import Scenario

DEFAULT_GRID_SIZE = 21
_TOLERANCE = {"rel_tol": 1e-12, "abs_tol": 1e-9}

# Reported in this order. Units: "units" means units per period.
METRICS = (
    "test_mae",
    "mean_benchmark_mae",
    "oracle_mae",
    "test_wape",
    "oracle_wape",
    "response_mae",
    "response_relative_error",
    "grid_regret",
    "grid_relative_regret",
)


class HarnessError(RuntimeError):
    """The benchmark harness found an internal inconsistency."""


def price_grid(low: float, high: float, size: int) -> list[float]:
    """Evenly spaced prices from low to high inclusive, never outside [low, high]."""
    if type(size) is not int or size < 2:
        raise ValueError("grid size must be an integer of at least 2")
    if low == high:
        return [low]
    step = (high - low) / (size - 1)
    return [*(min(high, low + step * index) for index in range(size - 1)), high]


def _first_argmax(values: list[float]) -> int:
    # Ties resolve to the lowest price, so the choice is deterministic.
    return max(range(len(values)), key=lambda index: (values[index], -index))


def evaluate_run(scenario: Scenario, seed: int, grid_size: int = DEFAULT_GRID_SIZE) -> dict:
    """Generate one series, run ``fit_demand`` and score it against ground truth."""
    series = scenario.generate(seed)
    rows = series.observations
    record: dict = {"seed": seed, "dataset_sha256": series.sha256()}
    try:
        study = fit_demand(
            rows, validation_size=scenario.validation_size, test_size=scenario.test_size
        )
    except ValueError as error:
        return {**record, "status": "rejected", "message": str(error)}

    fitting = rows[: -scenario.test_size]
    test = rows[-scenario.test_size :]
    if study.first_test_period != test[0].period:
        raise HarnessError("AutoPricing and the harness disagree on the test block")

    fitting_mean = fmean(row.units for row in fitting)
    mean_benchmark_mae = fmean(abs(fitting_mean - row.units) for row in test)
    if not isclose(mean_benchmark_mae, study.mean_baseline_test_mae, **_TOLERANCE):
        raise HarnessError("reported mean benchmark MAE does not match the harness")

    # Test-block predictions are only available through scenarios() inside the
    # fitted price range. Verify the reported test MAE whenever that is possible.
    test_prices = [row.price for row in test]
    verified = all(study.min_fitted_price <= p <= study.max_fitted_price for p in test_prices)
    if verified:
        projected = study.scenarios(test_prices, unit_cost=scenario.unit_cost)
        recomputed = fmean(
            abs(s.projected_units - r.units) for s, r in zip(projected, test, strict=True)
        )
        if not isclose(recomputed, study.test_mae, **_TOLERANCE):
            raise HarnessError("reported test MAE does not match the harness")

    test_units = sum(row.units for row in test)
    oracle_mae = fmean(abs(scenario.expected_units(row.price) - row.units) for row in test)

    grid = price_grid(study.min_fitted_price, study.max_fitted_price, grid_size)
    projections = study.scenarios(grid, unit_cost=scenario.unit_cost)
    truth = [scenario.expected_units(price) for price in grid]
    true_contribution = [
        (price - scenario.unit_cost) * units for price, units in zip(grid, truth, strict=True)
    ]
    chosen = _first_argmax([s.projected_contribution for s in projections])
    best = _first_argmax(true_contribution)
    regret = true_contribution[best] - true_contribution[chosen]
    response_mae = fmean(
        abs(s.projected_units - t) for s, t in zip(projections, truth, strict=True)
    )

    metrics = {
        "test_mae": study.test_mae,
        "mean_benchmark_mae": mean_benchmark_mae,
        "oracle_mae": oracle_mae,
        # WAPE = sum |error| / sum actual units, undefined without test sales.
        "test_wape": study.test_mae * len(test) / test_units if test_units else None,
        "oracle_wape": oracle_mae * len(test) / test_units if test_units else None,
        "response_mae": response_mae,
        "response_relative_error": response_mae / fmean(truth),
        "grid_regret": regret,
        "grid_relative_regret": (
            regret / true_contribution[best] if true_contribution[best] > 0 else None
        ),
    }
    return {
        **record,
        "status": "ok",
        "selected_model": study.model_name,
        "test_mae_verified": verified,
        "fitted_price_range": [study.min_fitted_price, study.max_fitted_price],
        "chosen_price": grid[chosen],
        "best_grid_price": grid[best],
        "metrics": metrics,
    }


def summarize(runs: list[dict]) -> dict:
    """Median, quartiles and range of each metric across successful runs."""
    successful = [run for run in runs if run["status"] == "ok"]
    summary: dict = {
        "runs": len(runs),
        "status": dict(sorted(Counter(run["status"] for run in runs).items())),
        "selected_model": dict(
            sorted(Counter(run["selected_model"] for run in successful).items())
        ),
        "test_mae_verified": sum(run["test_mae_verified"] for run in successful),
        "metrics": {},
    }
    for name in METRICS:
        values = sorted(
            run["metrics"][name] for run in successful if run["metrics"][name] is not None
        )
        if not values:
            summary["metrics"][name] = {"n": 0}
            continue
        q1, median, q3 = (
            quantiles(values, n=4, method="inclusive") if len(values) > 1 else values * 3
        )
        summary["metrics"][name] = {
            "n": len(values),
            "median": median,
            "q1": q1,
            "q3": q3,
            "min": values[0],
            "max": values[-1],
        }
    return summary


def evaluate_scenario(
    scenario: Scenario, seeds: list[int], grid_size: int = DEFAULT_GRID_SIZE
) -> dict:
    """Evaluate every seed and attach the scenario's documented process."""
    runs = [evaluate_run(scenario, seed, grid_size) for seed in seeds]
    return {
        "id": scenario.id,
        "category": scenario.category,
        "data": "synthetic",
        "description": scenario.description,
        "expectation": scenario.expectation,
        "data_generating_process": scenario.describe(),
        "summary": summarize(runs),
        "runs": runs,
    }
