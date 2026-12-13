"""Computational workloads for AutoPricing performance benchmarks.

Each workload separates untimed setup from the timed call. Setup is cached per
process, so a benchmark worker generates its data once. Inputs come from the
seeded ``linear-randomized`` scenario, lengthened to the requested number of
daily periods. Validation and test blocks stay at 14 periods each.

This module has no dependency on a benchmark runner, so tests can check that
every workload runs and returns the expected result.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import cache

from autopricing import DemandStudy, Observation, ScenarioBatch, fit_demand
from benchmarks.synthetic import scenario_by_id

SEED = 0
UNIT_COST = 2.0
SCENARIO_ID = "linear-randomized"
STUDY_PERIODS = 1_000

FULL_PERIODS = (112, 1_000, 10_000, 100_000)
FULL_CANDIDATES = (21, 1_000, 100_000)
SMOKE_PERIODS = (112,)
SMOKE_CANDIDATES = (21,)
PORTFOLIO_PERIODS = 112
PORTFOLIO_GRID = 21
FULL_PRODUCTS = (100, 1_000)
SMOKE_PRODUCTS = (10,)


@dataclass(frozen=True, slots=True)
class Workload:
    """A named timed call and the setup that prepares its argument."""

    name: str
    size: int
    setup: Callable[[], object]
    call: Callable[[object], object]


@cache
def observations(periods: int) -> tuple[Observation, ...]:
    """Seeded observations for the requested number of daily periods."""
    scenario = replace(scenario_by_id(SCENARIO_ID), periods=periods)
    return scenario.generate(SEED).observations


@cache
def raw_rows(periods: int) -> tuple[tuple, ...]:
    """Unvalidated (period, price, units) tuples for measuring input validation."""
    return tuple((row.period, row.price, row.units) for row in observations(periods))


@cache
def study() -> DemandStudy:
    """A fitted study shared by the scenario-projection workloads."""
    return _fit(observations(STUDY_PERIODS))


@cache
def candidate_prices(count: int) -> tuple[float, ...]:
    """Evenly spaced prices within the fitted range of ``study()``."""
    low, high = study().min_fitted_price, study().max_fitted_price
    step = (high - low) / (count - 1)
    return (*(min(high, low + step * index) for index in range(count - 1)), high)


@cache
def portfolio(products: int) -> tuple[tuple[tuple[Observation, ...], tuple[float, ...]], ...]:
    """Independent products, each with its own seed and a price grid over its fitted range.

    Product ``i`` uses seed ``i``. Grids come from an untimed preliminary fit, so the
    timed call repeats the fit and projects the same prices.
    """
    scenario = replace(scenario_by_id(SCENARIO_ID), periods=PORTFOLIO_PERIODS)
    items = []
    for seed in range(products):
        rows = scenario.generate(seed).observations
        fitted = _fit(rows)
        low, high = fitted.min_fitted_price, fitted.max_fitted_price
        step = (high - low) / (PORTFOLIO_GRID - 1)
        grid = (*(min(high, low + step * i) for i in range(PORTFOLIO_GRID - 1)), high)
        items.append((rows, grid))
    return tuple(items)


def _build_observations(rows: tuple[tuple, ...]) -> tuple[Observation, ...]:
    return tuple(Observation(period, price, units) for period, price, units in rows)


def _fit(rows: tuple[Observation, ...]) -> DemandStudy:
    return fit_demand(rows, validation_size=14, test_size=14)


def _project(prices: tuple[float, ...]) -> tuple:
    return study().scenarios(prices, unit_cost=UNIT_COST)


def _project_batch(prices: tuple[float, ...]) -> ScenarioBatch:
    return study().scenario_batch(prices, unit_cost=UNIT_COST)


def _price_portfolio(items: tuple) -> list[tuple]:
    return [_fit(rows).scenarios(grid, unit_cost=UNIT_COST) for rows, grid in items]


def workloads(
    periods: tuple[int, ...] = FULL_PERIODS,
    candidates: tuple[int, ...] = FULL_CANDIDATES,
    products: tuple[int, ...] = FULL_PRODUCTS,
) -> list[Workload]:
    """Workloads in reporting order, named ``<operation>/<size>``."""
    selected = [
        Workload(f"observations/{n}", n, lambda n=n: raw_rows(n), _build_observations)
        for n in periods
    ]
    selected += [Workload(f"fit_demand/{n}", n, lambda n=n: observations(n), _fit) for n in periods]
    selected += [
        Workload(f"scenarios/{k}", k, lambda k=k: candidate_prices(k), _project) for k in candidates
    ]
    selected += [
        Workload(f"scenario_batch/{k}", k, lambda k=k: candidate_prices(k), _project_batch)
        for k in candidates
    ]
    selected += [
        Workload(f"portfolio/{p}", p, lambda p=p: portfolio(p), _price_portfolio) for p in products
    ]
    return selected
