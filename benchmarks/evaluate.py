"""Evaluate AutoPricing and independent baselines against synthetic ground truth.

The harness owns the data, the split, the prediction requests and every metric.
It also recomputes what AutoPricing reports about itself and stops with
``HarnessError`` when the two disagree, because a silent mismatch would invalidate
the benchmark rather than describe model quality.

Metric families are kept separate, and there is no combined score:

* predictive: error on the untouched final block at the prices actually offered;
* price response: predicted units against E[units | do(price)] on a price grid;
* decision: regret of the contribution-maximizing grid price.
"""

from __future__ import annotations

import re
from collections import Counter
from math import isclose, isfinite
from statistics import fmean, quantiles

from autopricing import fit_demand
from benchmarks.methods import AUTOPRICING, BASELINES, FittedMethod, Method, MethodRejected
from benchmarks.synthetic import Scenario, SyntheticSeries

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

# Scored identically for every method. Test metrics cover only the periods the
# method predicted, and the two references are computed over that same subset.
METHOD_METRICS = (
    "test_mae",
    "test_wape",
    "covered_mean_benchmark_mae",
    "covered_oracle_mae",
    "response_mae",
    "response_relative_error",
    "grid_regret",
    "grid_relative_regret",
)
METRIC_FAMILIES = {
    "predictive": METHOD_METRICS[:4],
    "price_response": ("response_mae", "response_relative_error"),
    "decision": ("grid_regret", "grid_relative_regret"),
}
COMPARED_METRICS = ("test_mae", "response_mae", "grid_regret")
_METHOD_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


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


def _is_number(value: object) -> bool:
    try:
        return type(value) in (int, float) and isfinite(value)
    except OverflowError:  # an int too large for a float
        return False


def _validated(name: str, predictions: object, prices: list[float], low: float, high: float):
    if not isinstance(predictions, tuple) or len(predictions) != len(prices):
        raise HarnessError(f"{name} returned the wrong number of predictions")
    for price, value in zip(prices, predictions, strict=True):
        if value is None:
            if low <= price <= high:
                raise HarnessError(f"{name} abstained inside the history price range")
        elif not _is_number(value) or value < 0:
            raise HarnessError(f"{name} returned an invalid prediction")
    return predictions


def _validated_details(name: str, details: object) -> dict:
    valid = isinstance(details, dict) and all(
        isinstance(key, str) and (value is None or type(value) in (str, bool) or _is_number(value))
        for key, value in details.items()
    )
    if not valid:
        raise HarnessError(f"{name} returned details that are not finite JSON scalars")
    return dict(details)


def _score_method(
    name: str,
    fitted: FittedMethod,
    *,
    history_mean: float,
    test,
    grid: list[float],
    truth: list[float],
    true_contribution: list[float],
    best: int,
    unit_cost: float,
    history_range: tuple[float, float],
    expected_units,
) -> dict:
    """Validate one fitted method's output and compute every method metric."""
    low, high = history_range
    test_prices = [row.price for row in test]
    on_test = _validated(name, fitted.predict(tuple(test_prices)), test_prices, low, high)
    on_grid = _validated(name, fitted.predict(tuple(grid)), grid, low, high)
    details = _validated_details(name, fitted.details())

    covered = [(units, row) for units, row in zip(on_test, test, strict=True) if units is not None]
    covered_units = sum(row.units for _, row in covered)
    errors = [abs(units - row.units) for units, row in covered]
    test_mae = fmean(errors) if covered else None

    contribution = [(price - unit_cost) * units for price, units in zip(grid, on_grid, strict=True)]
    chosen = _first_argmax(contribution)
    regret = true_contribution[best] - true_contribution[chosen]
    response_mae = fmean(abs(units - t) for units, t in zip(on_grid, truth, strict=True))
    return {
        "status": "ok",
        "details": details,
        "test_covered": len(covered),
        "abstained_test_periods": [
            row.period.isoformat()
            for units, row in zip(on_test, test, strict=True)
            if units is None
        ],
        "chosen_price": grid[chosen],
        "metrics": {
            "test_mae": test_mae,
            "test_wape": sum(errors) / covered_units if covered and covered_units else None,
            "covered_mean_benchmark_mae": (
                fmean(abs(history_mean - row.units) for _, row in covered) if covered else None
            ),
            "covered_oracle_mae": (
                fmean(abs(expected_units(row.price) - row.units) for _, row in covered)
                if covered
                else None
            ),
            "response_mae": response_mae,
            "response_relative_error": response_mae / fmean(truth),
            "grid_regret": regret,
            "grid_relative_regret": (
                regret / true_contribution[best] if true_contribution[best] > 0 else None
            ),
        },
    }


def _fit_and_score(method: Method, history, validation_size: int, **scoring) -> tuple:
    try:
        fitted = method.fit(history, validation_size=validation_size)
    except MethodRejected as error:
        return None, {"status": "rejected", "message": str(error)}
    return fitted, _score_method(method.info.name, fitted, **scoring)


def _check_isolation(official, masked, prices: list[float]) -> None:
    """The fit without the test block must equal the official full-series fit."""
    fields = (
        "model_name",
        "validation_mae",
        "first_validation_period",
        "min_fitted_price",
        "max_fitted_price",
    )
    same = all(getattr(official, f) == getattr(masked, f) for f in fields) and [
        units.hex() for units in official.scenario_batch(prices, unit_cost=0.0).projected_units
    ] == [units.hex() for units in masked.scenario_batch(prices, unit_cost=0.0).projected_units]
    if not same:
        raise HarnessError("AutoPricing projections depend on the test block")


def _check_names(baselines: tuple[Method, ...]) -> None:
    names = [method.info.name for method in baselines]
    if (
        len(set(names)) != len(names)
        or AUTOPRICING.info.name in names
        or not all(_METHOD_NAME.match(name) for name in names)
    ):
        raise HarnessError("baseline names must be unique, lowercase and not 'autopricing'")


def _scoring(scenario: Scenario, history, test, grid_size: int) -> dict:
    """Everything every method is scored against, computed once from the history."""
    history_prices = [row.price for row in history]
    history_range = (min(history_prices), max(history_prices))
    grid = price_grid(*history_range, grid_size)
    truth = [scenario.expected_units(price) for price in grid]
    true_contribution = [
        (price - scenario.unit_cost) * units for price, units in zip(grid, truth, strict=True)
    ]
    return {
        "history_mean": fmean(row.units for row in history),
        "test": test,
        "grid": grid,
        "truth": truth,
        "true_contribution": true_contribution,
        "best": _first_argmax(true_contribution),
        "unit_cost": scenario.unit_cost,
        "history_range": history_range,
        "expected_units": scenario.expected_units,
    }


def _valid_split(scenario: Scenario, rows) -> bool:
    sizes = (scenario.validation_size, scenario.test_size)
    return all(type(size) is int and size >= 1 for size in sizes) and len(rows) > sizes[1]


def evaluate_series(
    scenario: Scenario,
    series: SyntheticSeries,
    grid_size: int = DEFAULT_GRID_SIZE,
    baselines: tuple[Method, ...] = BASELINES,
) -> dict:
    """Fit AutoPricing and every baseline on one series and score them identically."""
    _check_names(baselines)
    rows = series.observations
    record: dict = {"seed": series.seed, "dataset_sha256": series.sha256()}

    def baseline_records(history, scoring) -> dict:
        return {
            method.info.name: _fit_and_score(method, history, scenario.validation_size, **scoring)[
                1
            ]
            for method in baselines
        }

    try:
        study = fit_demand(
            rows, validation_size=scenario.validation_size, test_size=scenario.test_size
        )
    except ValueError as error:
        rejected = {"status": "rejected", "message": str(error)}
        methods: dict = {"autopricing": rejected}
        # Without a valid split there is no history to give the methods.
        if _valid_split(scenario, rows):
            history, test = rows[: -scenario.test_size], rows[-scenario.test_size :]
            scoring = _scoring(scenario, history, test, grid_size)
            masked, autopricing = _fit_and_score(
                AUTOPRICING, history, scenario.validation_size, **scoring
            )
            if masked is not None or autopricing != rejected:
                raise HarnessError("AutoPricing rejection depends on the test block") from None
            methods |= baseline_records(history, scoring)
        return {**record, **rejected, "methods": methods}

    history = rows[: -scenario.test_size]
    test = rows[-scenario.test_size :]
    scoring = _scoring(scenario, history, test, grid_size)
    history_mean, history_range = scoring["history_mean"], scoring["history_range"]
    grid, best = scoring["grid"], scoring["best"]

    if study.first_test_period != test[0].period:
        raise HarnessError("AutoPricing and the harness disagree on the test block")
    mean_benchmark_mae = fmean(abs(history_mean - row.units) for row in test)
    if not isclose(mean_benchmark_mae, study.mean_baseline_test_mae, **_TOLERANCE):
        raise HarnessError("reported mean benchmark MAE does not match the harness")
    if (study.min_fitted_price, study.max_fitted_price) != history_range:
        raise HarnessError("AutoPricing fitted price range does not match the harness history")

    masked, autopricing = _fit_and_score(AUTOPRICING, history, scenario.validation_size, **scoring)
    test_prices = [row.price for row in test]
    if masked is None:
        raise HarnessError("AutoPricing projections depend on the test block")
    in_range = [p for p in test_prices if history_range[0] <= p <= history_range[1]]
    _check_isolation(study, masked.study, grid + in_range)

    # Verify the reported test MAE whenever every test price is in the fitted range.
    verified = len(in_range) == len(test_prices)
    if verified:
        projected = study.scenario_batch(test_prices, unit_cost=scenario.unit_cost)
        recomputed = fmean(
            abs(units - row.units)
            for units, row in zip(projected.projected_units, test, strict=True)
        )
        if not isclose(recomputed, study.test_mae, **_TOLERANCE):
            raise HarnessError("reported test MAE does not match the harness")

    test_units = sum(row.units for row in test)
    oracle_mae = fmean(abs(scenario.expected_units(row.price) - row.units) for row in test)
    method_metrics = autopricing["metrics"]
    metrics = {
        "test_mae": study.test_mae,
        "mean_benchmark_mae": mean_benchmark_mae,
        "oracle_mae": oracle_mae,
        # WAPE = sum |error| / sum actual units, undefined without test sales.
        "test_wape": study.test_mae * len(test) / test_units if test_units else None,
        "oracle_wape": oracle_mae * len(test) / test_units if test_units else None,
        "response_mae": method_metrics["response_mae"],
        "response_relative_error": method_metrics["response_relative_error"],
        "grid_regret": method_metrics["grid_regret"],
        "grid_relative_regret": method_metrics["grid_relative_regret"],
    }
    return {
        **record,
        "status": "ok",
        "selected_model": study.model_name,
        "test_mae_verified": verified,
        "fitted_price_range": [study.min_fitted_price, study.max_fitted_price],
        "chosen_price": autopricing["chosen_price"],
        "best_grid_price": grid[best],
        "metrics": metrics,
        "methods": {"autopricing": autopricing, **baseline_records(history, scoring)},
    }


def evaluate_run(
    scenario: Scenario,
    seed: int,
    grid_size: int = DEFAULT_GRID_SIZE,
    baselines: tuple[Method, ...] = BASELINES,
) -> dict:
    """Generate one series and score AutoPricing and the baselines on it."""
    return evaluate_series(scenario, scenario.generate(seed), grid_size, baselines)


def _statistic(values: list[float]) -> dict:
    values = sorted(values)
    if not values:
        return {"n": 0}
    q1, median, q3 = quantiles(values, n=4, method="inclusive") if len(values) > 1 else values * 3
    return {
        "n": len(values),
        "median": median,
        "q1": q1,
        "q3": q3,
        "min": values[0],
        "max": values[-1],
    }


def _summarize_details(records: list[dict]) -> dict:
    keys = sorted({key for record in records for key in record["details"]})
    summary = {}
    for key in keys:
        values = [record["details"].get(key) for record in records]
        present = [value for value in values if value is not None]
        if present and all(type(value) in (str, bool) for value in present):
            summary[key] = dict(sorted(Counter(str(value) for value in present).items()))
        else:
            summary[key] = _statistic([value for value in present if _is_number(value)])
    return summary


def _summarize_methods(runs: list[dict]) -> dict:
    names = list(dict.fromkeys(name for run in runs for name in run.get("methods", {})))
    summary = {}
    for name in names:
        records = [run["methods"][name] for run in runs if name in run.get("methods", {})]
        ok = [record for record in records if record["status"] == "ok"]
        summary[name] = {
            "status": dict(sorted(Counter(record["status"] for record in records).items())),
            "test_covered": {
                "sum": sum(record["test_covered"] for record in ok),
                "full_coverage_runs": sum(not record["abstained_test_periods"] for record in ok),
            },
            "details": _summarize_details(ok),
            "metrics": {
                metric: _statistic(
                    [r["metrics"][metric] for r in ok if r["metrics"][metric] is not None]
                )
                for metric in METHOD_METRICS
            },
        }
    return summary


def _compare(runs: list[dict], baselines: list[str]) -> list[dict]:
    """Count, per metric, the runs where each method had the lower error."""
    comparisons = []
    for baseline in baselines:
        for metric in COMPARED_METRICS:
            counts = Counter()
            for run in runs:
                methods = run.get("methods", {})
                ours, theirs = methods.get("autopricing"), methods.get(baseline)
                paired = (
                    ours is not None
                    and theirs is not None
                    and ours["status"] == theirs["status"] == "ok"
                    and ours["metrics"][metric] is not None
                    and theirs["metrics"][metric] is not None
                    and (
                        metric != "test_mae"
                        or ours["abstained_test_periods"] == theirs["abstained_test_periods"]
                    )
                )
                if not paired:
                    counts["unpaired"] += 1
                    continue
                a, b = ours["metrics"][metric], theirs["metrics"][metric]
                if isclose(a, b, **_TOLERANCE):
                    counts["tied"] += 1
                elif b < a:
                    counts["baseline_lower"] += 1
                else:
                    counts["autopricing_lower"] += 1
            comparisons.append(
                {
                    "baseline": baseline,
                    "metric": metric,
                    "n": counts["baseline_lower"] + counts["autopricing_lower"] + counts["tied"],
                    "baseline_lower": counts["baseline_lower"],
                    "autopricing_lower": counts["autopricing_lower"],
                    "tied": counts["tied"],
                    "unpaired": counts["unpaired"],
                }
            )
    return comparisons


def summarize(runs: list[dict]) -> dict:
    """Median, quartiles and range of each metric across successful runs."""
    successful = [run for run in runs if run["status"] == "ok"]
    methods = _summarize_methods(runs)
    return {
        "runs": len(runs),
        "status": dict(sorted(Counter(run["status"] for run in runs).items())),
        "selected_model": dict(
            sorted(Counter(run["selected_model"] for run in successful).items())
        ),
        "test_mae_verified": sum(run["test_mae_verified"] for run in successful),
        "metrics": {
            name: _statistic(
                [run["metrics"][name] for run in successful if run["metrics"][name] is not None]
            )
            for name in METRICS
        },
        "methods": methods,
        "comparisons": _compare(runs, [name for name in methods if name != "autopricing"]),
    }


def evaluate_scenario(
    scenario: Scenario,
    seeds: list[int],
    grid_size: int = DEFAULT_GRID_SIZE,
    baselines: tuple[Method, ...] = BASELINES,
) -> dict:
    """Evaluate every seed and attach the scenario's documented process."""
    runs = [evaluate_run(scenario, seed, grid_size, baselines) for seed in seeds]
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
