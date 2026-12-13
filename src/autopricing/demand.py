"""Chronological evaluation of single-series, price-only demand baselines."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from math import isfinite
from statistics import StatisticsError, fmean, linear_regression


@dataclass(frozen=True, slots=True)
class Observation:
    """One period's offered price and observed units for a single product."""

    period: date
    price: float
    units: float

    def __post_init__(self) -> None:
        if type(self.period) is not date:
            raise ValueError("period must be a calendar date")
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
class _Model:
    name: str
    intercept: float
    slope: float = 0.0

    def predict(self, price: float) -> float:
        units = self.intercept + self.slope * price
        if not isfinite(units):
            raise ValueError("projected units are outside the supported numeric range")
        return max(0.0, units)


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
        """
        if not isfinite(unit_cost) or unit_cost < 0:
            raise ValueError("unit_cost must be nonnegative and finite")

        results = []
        for price in prices:
            if not self.min_fitted_price <= price <= self.max_fitted_price:
                raise ValueError("scenario prices must be within the fitted price bounds")
            units = self._model.predict(price)
            contribution = (price - unit_cost) * units
            if not isfinite(contribution):
                raise ValueError("projected contribution is outside the supported numeric range")
            results.append(Scenario(price, units, contribution))
        return tuple(results)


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
        final_model = _fit_linear(fitting)
        if final_model is None:
            raise ValueError("selected linear model could not be refitted")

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
