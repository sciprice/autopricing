"""Compare validation lengths when demand changes over time.

Run from the repository root::

    uv run --locked python -m benchmarks.drift --output benchmark-results/drift.json

The protocol is in docs/reports/2026-12-demand-drift.md. Selection, scoring and tables
come from ``benchmarks.rolling``. Only the data and the seeds differ.
"""

from __future__ import annotations

import sys
from dataclasses import asdict, dataclass
from datetime import timedelta
from random import Random
from statistics import fmean

from autopricing import Observation
from benchmarks import rolling
from benchmarks.synthetic import (
    FIRST_PERIOD,
    LinearDemand,
    RandomizedPrices,
    SyntheticSeries,
    _standard_uniform,
    poisson,
)

SUITE = "sciprice-demand-drift"
GENERATOR_VERSION = "synthetic-drift-v1"
FIRST_SEED = 600


@dataclass(frozen=True, slots=True)
class DriftScenario:
    """Linear demand that moves from ``start`` to ``end``, at once or gradually.

    ``change_day`` is the first day of the new demand after a sudden change. None means
    a gradual change from the first to the last day.
    """

    id: str
    description: str
    start: LinearDemand
    end: LinearDemand
    change_day: int | None = None
    prices: RandomizedPrices = RandomizedPrices(low=8.0, high=12.0)
    shock_scale: float = 6.0
    unit_cost: float = 2.0
    periods: int = 112
    test_size: int = 14

    def units_on(self, day: int, price: float) -> float:
        """True expected units on one day at an offered price."""
        if self.change_day is None:
            weight = day / (self.periods - 1)
        else:
            weight = float(day >= self.change_day)
        before, after = self.start.expected_units(price), self.end.expected_units(price)
        return before + weight * (after - before)

    def expected_units(self, price: float) -> float:
        """True expected units averaged over the test block, which every score uses."""
        days = range(self.periods - self.test_size, self.periods)
        return fmean(self.units_on(day, price) for day in days)

    def generate(self, seed: int) -> SyntheticSeries:
        """One series, with the same draw order as ``synthetic.Scenario.generate``."""
        rng = Random(seed)
        rows = []
        for day in range(self.periods):
            shock = _standard_uniform(rng)
            price = self.prices.price(rng, day, shock)
            rate = self.units_on(day, price) + self.shock_scale * shock
            if rate <= 0:
                raise ValueError(f"{self.id} produced a nonpositive rate")
            rows.append(Observation(FIRST_PERIOD + timedelta(days=day), price, poisson(rng, rate)))
        return SyntheticSeries(self.id, seed, tuple(rows))

    def describe(self) -> dict[str, object]:
        """JSON-ready description of the data-generating process."""
        return {"generator_version": GENERATOR_VERSION, **asdict(self)}


_STEADY = LinearDemand(50.0, -3.0)
_HIGH = LinearDemand(62.0, -3.0)
_FLAT = LinearDemand(20.0, 0.0)
_WEAK = LinearDemand(35.0, -1.5)
_STRONG = LinearDemand(65.0, -4.5)
_SPARSE = LinearDemand(3.0, -0.25)
_SPARSE_HIGH = LinearDemand(4.5, -0.25)
_SPARSE_SETTINGS = {
    "prices": RandomizedPrices(low=4.0, high=10.0),
    "shock_scale": 0.0,
    "unit_cost": 1.0,
}

SCENARIOS = (
    DriftScenario("steady", "Demand does not change.", _STEADY, _STEADY),
    DriftScenario("level-falls", "Demand falls gradually.", _HIGH, _STEADY),
    DriftScenario("level-rises", "Demand rises gradually.", _STEADY, _HIGH),
    DriftScenario("level-drops", "Demand drops after 70 days.", _HIGH, _STEADY, 70),
    DriftScenario("response-weakens", "Price matters less over time.", _STRONG, _WEAK),
    DriftScenario("response-strengthens", "Price matters more over time.", _WEAK, _STRONG),
    DriftScenario(
        "response-disappears", "Price stops mattering after 70 days.", _STEADY, _FLAT, 70
    ),
    DriftScenario("response-appears", "Price starts mattering after 70 days.", _FLAT, _STEADY, 70),
    DriftScenario(
        "sparse-steady", "Sparse demand does not change.", _SPARSE, _SPARSE, **_SPARSE_SETTINGS
    ),
    DriftScenario(
        "sparse-falls", "Sparse demand falls gradually.", _SPARSE_HIGH, _SPARSE, **_SPARSE_SETTINGS
    ),
)


def run(seeds: list[int]) -> dict:
    return rolling.run(seeds, SCENARIOS, SUITE, GENERATOR_VERSION)


def main(argv: list[str] | None = None) -> int:
    return rolling.main(
        argv, description=__doc__.splitlines()[0], first_seed=FIRST_SEED, run_study=run
    )


if __name__ == "__main__":
    sys.exit(main())
