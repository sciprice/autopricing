import re
from array import array
from dataclasses import FrozenInstanceError, replace
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction
from math import copysign, inf, nan
from random import Random

import pytest

from autopricing import DemandStudy, Observation, ScenarioBatch, fit_demand
from autopricing.demand import _Model


def observations(prices, units):
    start = date(2025, 1, 1)
    return [
        Observation(start + timedelta(days=index), price, quantity)
        for index, (price, quantity) in enumerate(zip(prices, units, strict=True))
    ]


def linear_study() -> DemandStudy:
    rng = Random(7)
    prices = [round(8 + 4 * rng.random(), 2) for _ in range(60)]
    units = [round(50 - 3 * price + rng.uniform(-1, 1), 1) for price in prices]
    study = fit_demand(observations(prices, units), validation_size=10, test_size=10)
    assert study.model_name == "linear"
    return study


def private_study(model: _Model, low: float, high: float) -> DemandStudy:
    template = linear_study()
    return replace(template, min_fitted_price=low, max_fitted_price=high, _model=model)


def exact(value):
    """A key that distinguishes every float bit pattern, and ints from floats."""
    return (type(value), value.hex() if isinstance(value, float) else value)


def as_columns(scenarios):
    return ScenarioBatch(
        tuple(s.price for s in scenarios),
        tuple(s.projected_units for s in scenarios),
        tuple(s.projected_contribution for s in scenarios),
    )


def assert_identical(batch: ScenarioBatch, expected: ScenarioBatch) -> None:
    for field in ("prices", "projected_units", "projected_contribution"):
        assert [exact(v) for v in getattr(batch, field)] == [
            exact(v) for v in getattr(expected, field)
        ], field


def outcome(call):
    try:
        return "ok", call()
    except Exception as error:  # noqa: BLE001 - comparing any exception type and message
        return type(error), str(error)


def assert_same_outcome(study, prices, unit_cost):
    expected = outcome(lambda: as_columns(study.scenarios(prices, unit_cost=unit_cost)))
    actual = outcome(lambda: study.scenario_batch(prices, unit_cost=unit_cost))
    assert actual[0] == expected[0]
    if expected[0] == "ok":
        assert_identical(actual[1], expected[1])
    else:
        assert actual[1] == expected[1]


@pytest.mark.parametrize("container", [list, tuple])
@pytest.mark.parametrize("unit_cost", [2.0, 0.0, 120.0, Fraction(1, 3), 3])
def test_batch_matches_scenarios_bit_for_bit(container, unit_cost):
    study = linear_study()
    low, high = study.min_fitted_price, study.max_fitted_price
    prices = container([low + (high - low) * index / 999 for index in range(999)] + [high, 9])

    batch = study.scenario_batch(prices, unit_cost=unit_cost)

    assert_identical(batch, as_columns(study.scenarios(prices, unit_cost=unit_cost)))
    assert type(batch.prices[-1]) is int


def test_mean_studies_project_the_same_units_at_every_price():
    rows = observations([10.0] * 6 + [9.0, 11.0], [5, 7, 6, 8, 6, 4, 7, 5])
    study = fit_demand(rows, validation_size=1, test_size=1)
    # Training uses one price, so only the mean is eligible. Validation widens the range.
    prices = [9.0, 9.5, 10.0]
    batch = study.scenario_batch(prices, unit_cost=1.0)

    assert study.model_name == "mean"
    assert (study.min_fitted_price, study.max_fitted_price) == (9.0, 10.0)
    assert len(set(map(float.hex, batch.projected_units))) == 1
    assert_identical(batch, as_columns(study.scenarios(prices, unit_cost=1.0)))


def test_zero_floor_is_positive_zero():
    rows = observations([1, 2, 3, 5, 2], [8, 4, 0, 0, 4])
    study = fit_demand(rows, validation_size=1, test_size=1)
    batch = study.scenario_batch([5], unit_cost=1)

    assert study.model_name == "linear"
    assert batch.projected_units == (0.0,) and batch.projected_contribution == (0.0,)
    assert copysign(1, batch.projected_units[0]) == 1.0

    negative_zero = private_study(_Model("linear", -0.0, -0.0), 1.0, 2.0)
    assert_same_outcome(negative_zero, [1.5], 0.0)
    assert copysign(1, negative_zero.scenario_batch([1.5], unit_cost=0.0).projected_units[0]) == 1


def test_seeded_random_studies_match_scenarios():
    rng = Random(20261213)
    for _ in range(300):
        periods = rng.randint(6, 60)
        digits = rng.choice([0, 2, 4])
        prices = [round(rng.uniform(0.5, 20), digits) or 1 for _ in range(periods)]
        if rng.random() < 0.2:
            prices[: periods // 2] = [prices[0]] * (periods // 2)
        if digits == 0:
            prices = [int(price) for price in prices]
        units = [rng.choice([0, 0, rng.randint(0, 40), rng.uniform(0, 40)]) for _ in prices]
        validation, test = rng.randint(1, 3), rng.randint(1, 3)
        if periods - validation - test < 2:
            continue
        study = fit_demand(observations(prices, units), validation_size=validation, test_size=test)
        low, high = study.min_fitted_price, study.max_fitted_price
        candidates = [rng.uniform(low, high) for _ in range(rng.randint(0, 50))]
        candidates += [low, high] + [p for p in prices if low <= p <= high][:5]
        candidates += candidates[:3]
        rng.shuffle(candidates)
        unit_cost = rng.choice([0, 0.5, rng.uniform(0, 30)])
        assert_same_outcome(study, candidates, unit_cost)
        assert_same_outcome(study, tuple(candidates), unit_cost)


@pytest.mark.parametrize(
    "make_prices",
    [
        lambda lo, hi: [lo - 0.01],
        lambda lo, hi: [hi + 0.01],
        lambda lo, hi: [nan],
        lambda lo, hi: [lo, nan],
        lambda lo, hi: [inf],
        lambda lo, hi: [-inf],
        lambda lo, hi: [lo, nan, hi + 1],
        lambda lo, hi: [lo, hi + 1, nan],
        lambda lo, hi: [10**400],
        lambda lo, hi: ["a"],
        lambda lo, hi: [lo, "a"],
        lambda lo, hi: [lo, None],
    ],
)
def test_errors_match_scenarios(make_prices):
    study = linear_study()
    prices = make_prices(study.min_fitted_price, study.max_fitted_price)
    expected = outcome(lambda: study.scenarios(prices, unit_cost=2.0))
    assert expected[0] is not None and expected[0] != "ok"

    with pytest.raises(expected[0], match=re.escape(expected[1])):
        study.scenario_batch(prices, unit_cost=2.0)


@pytest.mark.parametrize("unit_cost", [-1, nan, inf])
@pytest.mark.parametrize("prices", [[], [10.0], iter([10.0])])
def test_unit_cost_is_validated_first(unit_cost, prices):
    with pytest.raises(ValueError, match="unit_cost must be nonnegative and finite"):
        linear_study().scenario_batch(prices, unit_cost=unit_cost)


def test_overflow_errors_match_scenarios():
    units_overflow = private_study(_Model("linear", 1e308, 1e308), 1.0, 2.0)
    for prices in ([1.5], [1.0, 1.5]):
        with pytest.raises(ValueError, match="projected units are outside"):
            units_overflow.scenario_batch(prices, unit_cost=0)
        assert_same_outcome(units_overflow, prices, 0)

    contribution_overflow = private_study(_Model("mean", 1e308), 10.0, 20.0)
    with pytest.raises(ValueError, match="projected contribution is outside"):
        contribution_overflow.scenario_batch([15.0], unit_cost=0)
    # The first failure wins: element 0 overflows before element 1 is out of bounds.
    assert_same_outcome(contribution_overflow, [10.0, 25.0], 0)
    with pytest.raises(ValueError, match="projected contribution is outside"):
        contribution_overflow.scenario_batch([10.0, 25.0], unit_cost=0)


def forbid_reference(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("the reference path was used")

    monkeypatch.setattr(DemandStudy, "scenarios", fail)
    monkeypatch.setattr(_Model, "predict", fail)


def count_reference(monkeypatch):
    calls = []
    original = DemandStudy.scenarios

    def counted(self, prices, *, unit_cost):
        calls.append(prices)
        return original(self, prices, unit_cost=unit_cost)

    monkeypatch.setattr(DemandStudy, "scenarios", counted)
    return calls


@pytest.mark.parametrize("container", [list, tuple])
@pytest.mark.parametrize("unit_cost", [2.0, 3])
def test_floats_and_ints_take_the_columnar_path(monkeypatch, container, unit_cost):
    linear = linear_study()
    low, high = linear.min_fitted_price, linear.max_fitted_price
    mean = fit_demand(
        observations([10.0] * 6 + [9.0, 11.0], [5, 7, 6, 8, 6, 4, 7, 5]),
        validation_size=1,
        test_size=1,
    )
    cases = [
        (linear, container([low, high, 9, 10.5, 10.5, low])),
        (mean, container([9.0, 10, 9.5, 9.0])),
    ]
    expected = [as_columns(s.scenarios(prices, unit_cost=unit_cost)) for s, prices in cases]
    forbid_reference(monkeypatch)

    for (study, prices), reference in zip(cases, expected, strict=True):
        assert_identical(study.scenario_batch(prices, unit_cost=unit_cost), reference)


@pytest.mark.parametrize("price", [Fraction(9), True])
def test_other_numeric_types_take_the_reference_path(monkeypatch, price):
    study = linear_study() if price is not True else private_study(_Model("linear", 5, -1), 1, 2)
    expected = as_columns(study.scenarios([price], unit_cost=2))
    calls = count_reference(monkeypatch)

    batch = study.scenario_batch([price], unit_cost=2)

    assert len(calls) == 1
    assert_identical(batch, expected)
    assert type(batch.prices[0]) is type(price)


@pytest.mark.parametrize("unit_cost", [Fraction(2), True, Decimal(2)])
def test_other_unit_cost_types_take_the_reference_path(monkeypatch, unit_cost):
    study = linear_study()
    prices = [study.min_fitted_price, study.max_fitted_price]
    expected = outcome(lambda: as_columns(study.scenarios(prices, unit_cost=unit_cost)))
    calls = count_reference(monkeypatch)

    assert outcome(lambda: study.scenario_batch(prices, unit_cost=unit_cost))[0] == expected[0]
    assert len(calls) == 1


def test_type_check_cannot_be_spoofed_by_a_metaclass():
    class Spoof(type):
        def __hash__(cls):
            return hash(float)

        def __eq__(cls, other):
            return True

    class Unordered(float, metaclass=Spoof):
        def __lt__(self, other):
            return False

        def __gt__(self, other):
            return False

    class Unhashable(type):
        def __hash__(cls):
            raise RuntimeError("metaclass hash")

    class Plain(float, metaclass=Unhashable):
        pass

    study = linear_study()
    middle = (study.min_fitted_price + study.max_fitted_price) / 2
    assert_same_outcome(study, [Unordered(middle), Unordered(study.max_fitted_price + 100)], 1.0)
    assert_same_outcome(study, [Plain(middle)], 1.0)


def test_prices_are_read_once_at_the_start_of_the_call():
    study = linear_study()
    low, high = study.min_fitted_price, study.max_fitted_price
    prices = [low, None, low]

    class Mutating(float):
        def __sub__(self, other):
            prices[2] = 1e6
            return float(self) - other

    prices[1] = Mutating((low + high) / 2)
    batch = study.scenario_batch(prices, unit_cost=1.0)

    assert prices[2] == 1e6
    assert batch.prices[2] == low


class PriceList(list):
    pass


class PriceTuple(tuple):
    pass


@pytest.mark.parametrize(
    "prices",
    [
        iter([10.0]),
        (price for price in [10.0]),
        {10.0},
        range(9, 11),
        array("d", [10.0]),
        PriceList([10.0]),
        PriceTuple([10.0]),
    ],
    ids=["iterator", "generator", "set", "range", "array", "list-subclass", "tuple-subclass"],
)
def test_only_lists_and_tuples_are_accepted(prices):
    with pytest.raises(ValueError, match="prices must be a list or tuple"):
        linear_study().scenario_batch(prices, unit_cost=2.0)


def test_scenarios_still_accepts_iterators():
    study = linear_study()
    assert study.scenarios(iter([10.0]), unit_cost=2.0) == study.scenarios([10.0], unit_cost=2.0)


def test_empty_input_returns_empty_columns():
    study = linear_study()
    assert study.scenario_batch([], unit_cost=1) == study.scenario_batch((), unit_cost=1)
    assert study.scenario_batch([], unit_cost=1) == ScenarioBatch((), (), ())


def test_result_is_immutable_ordered_and_keeps_duplicates():
    study = linear_study()
    high, low = study.max_fitted_price, study.min_fitted_price
    prices = [high, low, high]
    batch = study.scenario_batch(prices, unit_cost=2.0)
    prices[0] = low

    assert batch.prices == (high, low, high)
    assert batch.projected_units[0] == batch.projected_units[2]
    assert all(isinstance(column, tuple) for column in (batch.prices, batch.projected_units))
    with pytest.raises(FrozenInstanceError):
        batch.prices = ()


def test_final_test_data_does_not_influence_batch_projections():
    fit_rows = observations([2, 4, 3, 5], [16, 12, 14, 10])
    test_period = fit_rows[-1].period + timedelta(days=1)
    original = fit_demand(
        [*fit_rows, Observation(test_period, 3, 14)], validation_size=1, test_size=1
    )
    perturbed = fit_demand(
        [*fit_rows, Observation(test_period, 100, 500)], validation_size=1, test_size=1
    )

    assert original.scenario_batch([3, 4.5], unit_cost=2) == perturbed.scenario_batch(
        [3, 4.5], unit_cost=2
    )
