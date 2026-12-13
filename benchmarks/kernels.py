"""Alternative computation strategies for AutoPricing's inner loops.

These kernels exist to compare costs, not to replace the library. Each strategy
computes the same quantities as the public API and must match it: projections
exactly, means and regression coefficients within stated tolerances. The NumPy
strategies are timed both with prepared arrays and with conversion from
``Observation`` rows, because any accelerated backend would pay that conversion.

Strategies:

* ``objects``: the public API (``DemandStudy.scenarios`` or the generator-based
  reductions that ``fit_demand`` uses);
* ``lists``: plain Python lists, validated once per batch instead of per item;
* ``numpy``: NumPy arrays that already exist;
* ``numpy_convert``: NumPy, including conversion from ``Observation`` rows or a tuple of prices.
"""

from __future__ import annotations

from dataclasses import replace
from functools import cache
from math import isfinite
from statistics import fmean, linear_regression

import numpy as np

from autopricing import DemandStudy, Observation, fit_demand
from benchmarks.synthetic import scenario_by_id
from benchmarks.workloads import SCENARIO_ID, UNIT_COST, Workload

KERNEL_PERIODS = 1_000
FULL_KERNEL_SIZES = (1_000, 100_000)
SMOKE_KERNEL_SIZES = (1_000,)
STRATEGIES = ("objects", "lists", "numpy", "numpy_convert")


@cache
def linear_case() -> tuple[int, DemandStudy, float, float]:
    """The first seed whose 1,000-period study selects the linear model.

    Returns the seed, the study, and the intercept and slope that ``fit_demand``
    refits on the same rows with the same function.
    """
    scenario = replace(scenario_by_id(SCENARIO_ID), periods=KERNEL_PERIODS)
    for seed in range(100):
        rows = scenario.generate(seed).observations
        study = fit_demand(rows, validation_size=14, test_size=14)
        if study.model_name == "linear":
            fitting = rows[:-14]
            slope, intercept = linear_regression(
                [row.price for row in fitting], [row.units for row in fitting]
            )
            return seed, study, intercept, slope
    raise RuntimeError("no seed selected the linear model")


@cache
def kernel_prices(count: int) -> tuple[float, ...]:
    """Evenly spaced prices inside the linear study's fitted range."""
    study = linear_case()[1]
    low, high = study.min_fitted_price, study.max_fitted_price
    step = (high - low) / (count - 1)
    return (*(min(high, low + step * index) for index in range(count - 1)), high)


@cache
def kernel_rows(count: int) -> tuple[Observation, ...]:
    """Seeded observations for the reduction kernels."""
    scenario = replace(scenario_by_id(SCENARIO_ID), periods=count)
    return scenario.generate(0).observations


def project_objects(prices: tuple[float, ...]) -> tuple:
    return linear_case()[1].scenarios(prices, unit_cost=UNIT_COST)


def project_lists(prices: tuple[float, ...]) -> tuple[list[float], list[float]]:
    _, study, intercept, slope = linear_case()
    if not all(map(isfinite, prices)):
        raise ValueError("prices must be finite")
    if min(prices) < study.min_fitted_price or max(prices) > study.max_fitted_price:
        raise ValueError("scenario prices must be within the fitted price bounds")
    units = [max(0.0, intercept + slope * price) for price in prices]
    contribution = [(price - UNIT_COST) * unit for price, unit in zip(prices, units, strict=True)]
    return units, contribution


def project_numpy(prices: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    _, study, intercept, slope = linear_case()
    if not np.isfinite(prices).all():
        raise ValueError("prices must be finite")
    if prices.min() < study.min_fitted_price or prices.max() > study.max_fitted_price:
        raise ValueError("scenario prices must be within the fitted price bounds")
    units = np.maximum(0.0, intercept + slope * prices)
    return units, (prices - UNIT_COST) * units


def project_numpy_convert(prices: tuple[float, ...]) -> tuple[np.ndarray, np.ndarray]:
    return project_numpy(np.fromiter(prices, dtype=np.float64, count=len(prices)))


def mean_objects(rows: tuple[Observation, ...]) -> float:
    return fmean(row.units for row in rows)


def mean_lists(units: list[float]) -> float:
    return fmean(units)


def mean_numpy(units: np.ndarray) -> float:
    return float(units.mean())


def mean_numpy_convert(rows: tuple[Observation, ...]) -> float:
    return float(np.fromiter((row.units for row in rows), np.float64, len(rows)).mean())


def ols_objects(rows: tuple[Observation, ...]) -> tuple[float, float]:
    slope, intercept = linear_regression([row.price for row in rows], [row.units for row in rows])
    return intercept, slope


def ols_lists(columns: tuple[list[float], list[float]]) -> tuple[float, float]:
    slope, intercept = linear_regression(*columns)
    return intercept, slope


def ols_numpy(columns: tuple[np.ndarray, np.ndarray]) -> tuple[float, float]:
    prices, units = columns
    price_mean, units_mean = prices.mean(), units.mean()
    centered = prices - price_mean
    slope = float(centered @ (units - units_mean) / (centered @ centered))
    return float(units_mean - slope * price_mean), slope


def ols_numpy_convert(rows: tuple[Observation, ...]) -> tuple[float, float]:
    prices = np.fromiter((row.price for row in rows), np.float64, len(rows))
    units = np.fromiter((row.units for row in rows), np.float64, len(rows))
    return ols_numpy((prices, units))


def _columns(count: int) -> tuple[list[float], list[float]]:
    rows = kernel_rows(count)
    return [row.price for row in rows], [row.units for row in rows]


def _arrays(count: int) -> tuple[np.ndarray, np.ndarray]:
    prices, units = _columns(count)
    return np.array(prices, dtype=np.float64), np.array(units, dtype=np.float64)


def kernel_workloads(sizes: tuple[int, ...] = FULL_KERNEL_SIZES) -> list[Workload]:
    """Kernel comparisons named ``kernel.<operation>/<strategy>/<size>``."""
    setups = {
        "project": {
            "objects": (kernel_prices, project_objects),
            "lists": (kernel_prices, project_lists),
            "numpy": (lambda n: np.array(kernel_prices(n)), project_numpy),
            "numpy_convert": (kernel_prices, project_numpy_convert),
        },
        "mean": {
            "objects": (kernel_rows, mean_objects),
            "lists": (lambda n: _columns(n)[1], mean_lists),
            "numpy": (lambda n: _arrays(n)[1], mean_numpy),
            "numpy_convert": (kernel_rows, mean_numpy_convert),
        },
        "ols": {
            "objects": (kernel_rows, ols_objects),
            "lists": (_columns, ols_lists),
            "numpy": (_arrays, ols_numpy),
            "numpy_convert": (kernel_rows, ols_numpy_convert),
        },
    }
    return [
        Workload(f"kernel.{operation}/{strategy}/{n}", n, lambda s=setup, n=n: s(n), call)
        for operation, strategies in setups.items()
        for strategy, (setup, call) in strategies.items()
        for n in sizes
    ]
