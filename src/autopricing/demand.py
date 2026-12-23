"""Chronological evaluation of single-series, price-only demand baselines."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from math import isfinite
from statistics import StatisticsError, fmean, linear_regression


def _plain_number(value: float) -> float:
    """Return floats and ints unchanged and any other real number as a float.

    Fixed-width integers wrap around when a cost exceeds a price, and Decimal does not
    mix with float. isfinite rejects strings, which float would parse.
    """
    if type(value) is float or type(value) is int:
        return value
    isfinite(value)
    return float(value)


@dataclass(frozen=True, slots=True)
class Observation:
    """One period's offered price and observed units for a single product.

    Price and units accept any real number. Types other than float and int, such as
    Decimal and NumPy scalars, are stored as float.
    """

    period: date
    price: float
    units: float

    def __post_init__(self) -> None:
        if type(self.period) is not date:
            raise ValueError("period must be a calendar date")
        # Assign only on conversion: frozen assignment triples the cost of a row.
        for name, value in (("price", self.price), ("units", self.units)):
            if type(value) is not float and type(value) is not int:
                object.__setattr__(self, name, _plain_number(value))
        if not isfinite(self.price) or self.price <= 0:
            raise ValueError("price must be positive and finite")
        if not isfinite(self.units) or self.units < 0:
            raise ValueError("units must be nonnegative and finite")


@dataclass(frozen=True, slots=True)
class Scenario:
    """A model projection for one candidate price."""

    price: float
    projected_units: float
    projected_contribution: float


@dataclass(frozen=True, slots=True)
class ScenarioBatch:
    """Model projections for many candidate prices, as aligned columns.

    Element i of each tuple describes the i-th requested price, in request order,
    duplicates included. Values returned by ``DemandStudy.scenario_batch`` equal the
    matching ``Scenario`` fields from ``DemandStudy.scenarios`` bit for bit. Like
    ``Scenario``, the constructor does not validate its arguments.
    """

    prices: tuple[float, ...]
    projected_units: tuple[float, ...]
    projected_contribution: tuple[float, ...]


# Identities of the exact types for which comparing min() and max() with the bounds
# equals comparing every price. Comparing ids avoids metaclass __hash__ and __eq__ hooks.
_BATCH_TYPE_IDS = frozenset((id(float), id(int)))


@dataclass(frozen=True, slots=True)
class _Model:
    name: str
    intercept: float
    slope: float = 0.0

    # predict and predict_many must apply the same operations in the same order:
    # scenario_batch promises bitwise equality with scenarios, and native kernels
    # will be held to the same reference.
    def predict(self, price: float) -> float:
        units = self.intercept + self.slope * price
        if not isfinite(units):
            raise ValueError("projected units are outside the supported numeric range")
        return max(0.0, units)

    def predict_many(self, prices: Sequence[float]) -> list[float] | None:
        """Floored units for every price, or None if any raw projection is not finite."""
        raw = [self.intercept + self.slope * price for price in prices]
        if not all(map(isfinite, raw)):
            return None
        # Equal to max(0.0, units) for finite units, including -0.0 -> 0.0.
        return [units if units > 0.0 else 0.0 for units in raw]


def _fit_linear(rows: Sequence[Observation]) -> _Model | None:
    # Centering identical floats around a rounded mean can yield nonzero variance.
    if all(row.price == rows[0].price for row in rows):
        return None
    try:
        slope, intercept = linear_regression(
            [row.price for row in rows], [row.units for row in rows]
        )
    except StatisticsError:
        return None
    if not isfinite(slope) or not isfinite(intercept):
        return None
    return _Model("linear", intercept, slope)


def _mae(model: _Model, rows: Sequence[Observation]) -> float:
    return fmean(abs(model.predict(row.price) - row.units) for row in rows)


@dataclass(frozen=True, slots=True)
class DemandStudy:
    """Selected baseline, validation scores, and untouched final test scores."""

    validation_mae: tuple[tuple[str, float], ...]
    test_mae: float
    mean_baseline_test_mae: float
    first_validation_period: date
    first_test_period: date
    min_fitted_price: float
    max_fitted_price: float
    _model: _Model

    @property
    def model_name(self) -> str:
        """Name of the selected baseline."""
        return self._model.name

    def scenarios(self, prices: Iterable[float], *, unit_cost: float) -> tuple[Scenario, ...]:
        """Project contribution for caller-provided prices within fitted price bounds.

        Contribution is (price - unit cost) × projected units in one period.
        The projection is associational and cannot identify a pricing intervention's effect.
        Prices and unit cost of types other than float and int are converted to float.
        """
        unit_cost = _plain_number(unit_cost)
        if not isfinite(unit_cost) or unit_cost < 0:
            raise ValueError("unit_cost must be nonnegative and finite")

        results = []
        for price in map(_plain_number, prices):
            if not self.min_fitted_price <= price <= self.max_fitted_price:
                raise ValueError(
                    "scenario prices must be within the fitted price bounds, "
                    f"{self.min_fitted_price} to {self.max_fitted_price}"
                )
            units = self._model.predict(price)
            contribution = (price - unit_cost) * units
            if not isfinite(contribution):
                raise ValueError("projected contribution is outside the supported numeric range")
            results.append(Scenario(price, units, contribution))
        return tuple(results)

    def scenario_batch(
        self, prices: list[float] | tuple[float, ...], *, unit_cost: float
    ) -> ScenarioBatch:
        """Project contribution for a list or tuple of prices within fitted price bounds.

        Returns the values that ``scenarios(prices, unit_cost=unit_cost)`` returns, as
        columns, bit for bit. Invalid input raises the same exception and message for
        the first failing price. The prices are copied once at the start of the call.
        Other containers, including list and tuple subclasses, iterators and arrays,
        raise ValueError; use ``scenarios`` for those.

        Only prices of exact type float or int, with a float or int unit cost, take the
        columnar path that avoids creating one object per price. Other numbers, such as
        NumPy scalars, Decimal or Fraction, are converted to float and give the same
        results through ``scenarios`` at its cost or more. Convert them with ``float``
        first to avoid that.

        Contribution is (price - unit cost) × projected units in one period.
        The projection is associational and cannot identify a pricing intervention's
        effect. When ``model_name`` is ``"mean"``, the selected model has no price
        response, so projected units are the same at every price. That does not show
        demand is insensitive to price.
        """
        if not isfinite(unit_cost) or unit_cost < 0:
            raise ValueError("unit_cost must be nonnegative and finite")
        if type(prices) is not list and type(prices) is not tuple:
            raise ValueError("prices must be a list or tuple")
        prices = tuple(prices)
        if not prices:
            return ScenarioBatch((), (), ())

        # Columnar path for exact floats and ints. Any anomaly replays the scalar
        # reference, which raises the reference error for the first failing price.
        # NaN can pass the min/max bounds check, but then makes a projection non-finite.
        if (
            id(type(unit_cost)) in _BATCH_TYPE_IDS
            and set(map(id, map(type, prices))) <= _BATCH_TYPE_IDS
            and self.min_fitted_price <= min(prices)
            and max(prices) <= self.max_fitted_price
        ):
            try:
                units = self._model.predict_many(prices)
                if units is not None:
                    contribution = [
                        (price - unit_cost) * projected
                        for price, projected in zip(prices, units, strict=True)
                    ]
                    if all(map(isfinite, contribution)):
                        return ScenarioBatch(prices, tuple(units), tuple(contribution))
            except ArithmeticError:
                pass

        scenarios = self.scenarios(prices, unit_cost=unit_cost)
        return ScenarioBatch(
            tuple(s.price for s in scenarios),
            tuple(s.projected_units for s in scenarios),
            tuple(s.projected_contribution for s in scenarios),
        )


def fit_demand(
    observations: Iterable[Observation], *, validation_size: int, test_size: int
) -> DemandStudy:
    """Select by validation MAE, refit, then score on the final periods.

    Supply strictly increasing dates. Validation and test sizes count observed
    periods. The initial training block needs at least two periods. The mean
    model wins ties and is the sole candidate when training prices are constant.
    """
    rows = tuple(observations)
    for name, size in (("validation_size", validation_size), ("test_size", test_size)):
        if type(size) is not int or size < 1:
            raise ValueError(f"{name} must be a positive integer")
    if len(rows) - validation_size - test_size < 2:
        raise ValueError("at least two training periods are required")
    if any(left.period >= right.period for left, right in zip(rows, rows[1:], strict=False)):
        raise ValueError("periods must be strictly increasing")

    train_end = len(rows) - validation_size - test_size
    test_start = len(rows) - test_size
    train = rows[:train_end]
    validation = rows[train_end:test_start]
    fitting = rows[:test_start]
    test = rows[test_start:]

    mean_model = _Model("mean", fmean(row.units for row in train))
    linear_model = _fit_linear(train)
    candidates = (mean_model,) if linear_model is None else (mean_model, linear_model)
    scores = tuple((model.name, _mae(model, validation)) for model in candidates)
    selected, _ = min(scores, key=lambda score: score[1])

    final_mean = _Model("mean", fmean(row.units for row in fitting))
    final_model = final_mean
    if selected == "linear":
        refitted = _fit_linear(fitting)
        if refitted is None:
            raise ValueError("selected linear model could not be refitted")
        final_model = refitted

    return DemandStudy(
        validation_mae=scores,
        test_mae=_mae(final_model, test),
        mean_baseline_test_mae=_mae(final_mean, test),
        first_validation_period=validation[0].period,
        first_test_period=test[0].period,
        min_fitted_price=min(row.price for row in fitting),
        max_fitted_price=max(row.price for row in fitting),
        _model=final_model,
    )
