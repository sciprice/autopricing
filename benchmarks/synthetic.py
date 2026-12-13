"""Reproducible synthetic pricing data with known ground truth.

Every scenario draws only from ``random.Random.random``. Python guarantees that
method's sequence for a given integer seed across versions, unlike helpers such
as ``gauss`` or ``choice``. Units are Poisson counts per daily period, so the
expected units at an offered price are known exactly.

The unobserved demand shock has mean zero and unit variance. Its distribution is
bounded so that every Poisson rate stays positive without clipping, which keeps
``expected_units`` equal to the interventional mean E[units | do(price)].
"""

from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from math import exp, isfinite, sqrt
from random import Random
from typing import Protocol

from autopricing import Observation

GENERATOR_VERSION = "synthetic-v1"
FIRST_PERIOD = date(2024, 1, 1)
_SQRT3 = sqrt(3.0)


def _standard_uniform(rng: Random) -> float:
    """Uniform draw on [-sqrt(3), sqrt(3)): mean zero and unit variance."""
    return _SQRT3 * (2.0 * rng.random() - 1.0)


def poisson(rng: Random, rate: float) -> int:
    """Draw a Poisson count with Knuth's multiplication method.

    The method is exact and needs O(rate) uniform draws. Rates above 500 are
    rejected because exp(-rate) approaches the smallest normal double.
    """
    if not isfinite(rate) or not 0.0 <= rate <= 500.0:
        raise ValueError("Poisson rate must be finite and within [0, 500]")
    threshold = exp(-rate)
    count = 0
    product = rng.random()
    while product > threshold:
        count += 1
        product *= rng.random()
    return count


class Demand(Protocol):
    """Expected units per period as a function of the offered price."""

    def expected_units(self, price: float) -> float: ...


@dataclass(frozen=True, slots=True)
class LinearDemand:
    """E[units | do(price)] = intercept + slope × price."""

    intercept: float
    slope: float

    def expected_units(self, price: float) -> float:
        return self.intercept + self.slope * price


@dataclass(frozen=True, slots=True)
class ConstantElasticityDemand:
    """E[units | do(price)] = reference_units × (price / reference_price) ** elasticity."""

    reference_units: float
    reference_price: float
    elasticity: float

    def expected_units(self, price: float) -> float:
        return self.reference_units * (price / self.reference_price) ** self.elasticity


class PriceRule(Protocol):
    """Assigns the offered price for one period."""

    def price(self, rng: Random, period_index: int, shock: float) -> float: ...


@dataclass(frozen=True, slots=True)
class RandomizedPrices:
    """Prices drawn uniformly on [low, high], independent of the demand shock."""

    low: float
    high: float

    def price(self, rng: Random, period_index: int, shock: float) -> float:
        return round(self.low + (self.high - self.low) * rng.random(), 2)


@dataclass(frozen=True, slots=True)
class ConfoundedPrices:
    """Prices that rise with the unobserved demand shock, plus independent jitter.

    price = center + shock_loading × shock + jitter × standardized uniform.
    """

    center: float
    shock_loading: float
    jitter: float

    def price(self, rng: Random, period_index: int, shock: float) -> float:
        offset = self.shock_loading * shock + self.jitter * _standard_uniform(rng)
        return round(self.center + offset, 2)


@dataclass(frozen=True, slots=True)
class ConstantThenRandomizedPrices:
    """A single price for the first periods, then uniform prices on [low, high]."""

    constant_price: float
    constant_periods: int
    low: float
    high: float

    def price(self, rng: Random, period_index: int, shock: float) -> float:
        draw = rng.random()
        if period_index < self.constant_periods:
            return self.constant_price
        return round(self.low + (self.high - self.low) * draw, 2)


@dataclass(frozen=True, slots=True)
class SyntheticSeries:
    """Generated observations and the identifiers needed to reproduce them."""

    scenario_id: str
    seed: int
    observations: tuple[Observation, ...]

    def sha256(self) -> str:
        """Content hash of the series, independent of Python object layout."""
        digest = hashlib.sha256()
        for row in self.observations:
            digest.update(f"{row.period.isoformat()},{row.price!r},{row.units!r}\n".encode())
        return digest.hexdigest()


@dataclass(frozen=True, slots=True)
class Scenario:
    """A documented data-generating process with a fixed chronological split."""

    id: str
    category: str
    description: str
    expectation: str
    demand: LinearDemand | ConstantElasticityDemand
    prices: RandomizedPrices | ConfoundedPrices | ConstantThenRandomizedPrices
    shock_scale: float
    unit_cost: float
    periods: int = 112
    validation_size: int = 14
    test_size: int = 14

    def expected_units(self, price: float) -> float:
        """Ground-truth interventional mean units at an offered price."""
        return self.demand.expected_units(price)

    def generate(self, seed: int) -> SyntheticSeries:
        """Generate one series. Each period draws shock, then price, then units."""
        if type(seed) is not int or seed < 0:
            raise ValueError("seed must be a nonnegative integer")
        rng = Random(seed)
        rows = []
        for index in range(self.periods):
            shock = _standard_uniform(rng)
            price = self.prices.price(rng, index, shock)
            rate = self.expected_units(price) + self.shock_scale * shock
            if price <= 0 or rate <= 0:
                raise ValueError(f"{self.id} produced a nonpositive price or rate")
            rows.append(
                Observation(FIRST_PERIOD + timedelta(days=index), price, poisson(rng, rate))
            )
        return SyntheticSeries(self.id, seed, tuple(rows))

    def describe(self) -> dict[str, object]:
        """JSON-ready description of the data-generating process."""
        return {
            "generator_version": GENERATOR_VERSION,
            "demand": {"form": type(self.demand).__name__, **asdict(self.demand)},
            "prices": {"rule": type(self.prices).__name__, **asdict(self.prices)},
            "shock": "uniform on [-sqrt(3), sqrt(3)], mean 0, variance 1, unobserved",
            "shock_scale": self.shock_scale,
            "units": "Poisson(expected_units(price) + shock_scale × shock)",
            "unit_cost": self.unit_cost,
            "first_period": FIRST_PERIOD.isoformat(),
            "period": "1 day",
            "periods": self.periods,
            "validation_size": self.validation_size,
            "test_size": self.test_size,
        }


# Demand shared by the randomized and confounded scenarios, so that only the
# price-assignment mechanism differs between them.
_SHARED_LINEAR = LinearDemand(intercept=50.0, slope=-3.0)

SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        id="linear-randomized",
        category="demand",
        description=(
            "Linear demand with an unobserved demand shock. Prices are randomized "
            "independently of the shock."
        ),
        expectation=(
            "Well specified for the linear baseline. Prices are exogenous, so the "
            "fitted price response should approach the true response."
        ),
        demand=_SHARED_LINEAR,
        prices=RandomizedPrices(low=8.0, high=12.0),
        shock_scale=6.0,
        unit_cost=2.0,
    ),
    Scenario(
        id="linear-confounded",
        category="causal",
        description=(
            "The same demand as linear-randomized, but the price setter raises prices "
            "when the unobserved demand shock is high."
        ),
        expectation=(
            "Price carries information about the shock, so it can improve held-out "
            "accuracy while the price-only fit misstates the response to a price change."
        ),
        demand=_SHARED_LINEAR,
        prices=ConfoundedPrices(center=10.0, shock_loading=1.0, jitter=0.3),
        shock_scale=6.0,
        unit_cost=2.0,
    ),
    Scenario(
        id="constant-elasticity-randomized",
        category="demand",
        description=(
            "Constant-elasticity demand (elasticity -2.5) with randomized prices "
            "over a wide range and no demand shock."
        ),
        expectation=(
            "Misspecified for the linear and mean baselines. Curvature should "
            "appear as response error and grid regret."
        ),
        demand=ConstantElasticityDemand(
            reference_units=40.0, reference_price=10.0, elasticity=-2.5
        ),
        prices=RandomizedPrices(low=5.0, high=15.0),
        shock_scale=0.0,
        unit_cost=4.0,
    ),
    Scenario(
        id="intermittent-randomized",
        category="demand",
        description=(
            "Low-volume linear demand between 0.5 and 2 expected units per day, "
            "producing many zero-sale periods."
        ),
        expectation=(
            "Count noise dominates. Validation can favor the mean, and relative "
            "errors are large even for a correctly specified model."
        ),
        demand=LinearDemand(intercept=3.0, slope=-0.25),
        prices=RandomizedPrices(low=4.0, high=10.0),
        shock_scale=0.0,
        unit_cost=1.0,
    ),
    Scenario(
        id="constant-training-price",
        category="robustness",
        description=(
            "Linear demand where all 84 training periods use one price. Validation "
            "and test periods are randomized between 9 and 11."
        ),
        expectation=(
            "The training block cannot identify a price response, so only the mean "
            "baseline is eligible and projections are flat across prices."
        ),
        demand=LinearDemand(intercept=80.0, slope=-5.0),
        prices=ConstantThenRandomizedPrices(
            constant_price=10.0, constant_periods=84, low=9.0, high=11.0
        ),
        shock_scale=0.0,
        unit_cost=3.0,
    ),
)


def scenario_by_id(scenario_id: str) -> Scenario:
    """Look up a registered scenario."""
    for scenario in SCENARIOS:
        if scenario.id == scenario_id:
            return scenario
    raise KeyError(f"unknown scenario: {scenario_id}")
