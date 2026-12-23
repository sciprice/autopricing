"""Properties of the whole workflow, checked against exact rational arithmetic."""

from datetime import date, datetime, timedelta
from fractions import Fraction
from math import sqrt
from random import Random
from statistics import NormalDist

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from autopricing import Observation, fit_demand

# Rounding error scales with the largest term that prediction adds or subtracts. Double
# precision gives about 1e-16, prices a cent apart near 100 lose up to 1e4, and 1e-9
# leaves room for sums over the history. This was set from that argument, not from results.
TOLERANCE = 1e-9

# Fixed examples keep pull request checks reproducible.
reproducible = settings(derandomize=True, deadline=None, max_examples=100, database=None)

prices = st.integers(1, 10_000).map(lambda cents: cents / 100)
units = st.integers(0, 1_000_000)


def observations(pairs):
    start = date(2025, 1, 1)
    return [
        Observation(start + timedelta(days=index), price, quantity)
        for index, (price, quantity) in enumerate(pairs)
    ]


@st.composite
def histories(draw):
    validation, test = draw(st.integers(1, 6)), draw(st.integers(1, 6))
    size = validation + test + draw(st.integers(2, 20))
    pool = draw(st.lists(prices, min_size=1, max_size=5))
    price = st.sampled_from(pool) | prices
    pairs = draw(st.lists(st.tuples(price, units), min_size=size, max_size=size))
    return observations(pairs), validation, test


def exact_mean(rows):
    return sum(Fraction(row.units) for row in rows) / len(rows), Fraction(0)


def exact_line(rows):
    x, y = [Fraction(row.price) for row in rows], [Fraction(row.units) for row in rows]
    x_mean, y_mean = sum(x) / len(x), sum(y) / len(y)
    variation = sum((value - x_mean) ** 2 for value in x)
    if variation == 0:
        return None
    slope = sum((a - x_mean) * (b - y_mean) for a, b in zip(x, y, strict=True)) / variation
    return y_mean - slope * x_mean, slope


def exact_predict(model, price):
    return max(Fraction(0), model[0] + model[1] * Fraction(price))


def exact_mae(model, rows):
    return sum(abs(exact_predict(model, r.price) - Fraction(r.units)) for r in rows) / len(rows)


def allowed_error(model, rows):
    largest = max(row.price for row in rows)
    peak = max(row.units for row in rows)
    return TOLERANCE * max(1.0, peak, abs(float(model[0])), abs(float(model[1])) * largest)


@reproducible
@given(histories())
def test_study_matches_exact_arithmetic(history):
    rows, validation_size, test_size = history
    study = fit_demand(rows, validation_size=validation_size, test_size=test_size)
    train = rows[: -validation_size - test_size]
    validation = rows[-validation_size - test_size : -test_size]
    fitting, test = rows[:-test_size], rows[-test_size:]

    candidates = {"mean": exact_mean(train)}
    if (line := exact_line(train)) is not None:
        candidates["linear"] = line
    errors = {name: exact_mae(model, validation) for name, model in candidates.items()}
    reported = dict(study.validation_mae)
    assert reported.keys() == errors.keys()
    for name, model in candidates.items():
        assert abs(reported[name] - float(errors[name])) <= allowed_error(model, rows)

    # An exact tie can fall either way once each score is rounded.
    if "linear" in errors:
        margin = abs(float(errors["linear"] - errors["mean"]))
        if margin > 2 * max(allowed_error(model, rows) for model in candidates.values()):
            assert study.model_name == min(errors, key=errors.get)
    else:
        assert study.model_name == "mean"

    mean = exact_mean(fitting)
    final = exact_line(fitting) if study.model_name == "linear" else mean
    assert abs(study.test_mae - float(exact_mae(final, test))) <= allowed_error(final, rows)
    assert abs(study.mean_baseline_test_mae - float(exact_mae(mean, test))) <= allowed_error(
        mean, rows
    )
    bounds = [study.min_fitted_price, study.max_fitted_price]
    assert bounds == [min(r.price for r in fitting), max(r.price for r in fitting)]
    for scenario in study.scenarios(bounds, unit_cost=0):
        exact = float(exact_predict(final, scenario.price))
        assert abs(scenario.projected_units - exact) <= allowed_error(final, rows)


@reproducible
@given(histories(), st.data())
def test_future_periods_only_change_test_scores(history, data):
    rows, validation_size, test_size = history
    future = data.draw(
        st.lists(st.tuples(prices, units), min_size=test_size, max_size=test_size), label="future"
    )
    changed = rows[:-test_size] + [
        Observation(row.period, price, quantity)
        for row, (price, quantity) in zip(rows[-test_size:], future, strict=True)
    ]
    first = fit_demand(rows, validation_size=validation_size, test_size=test_size)
    second = fit_demand(changed, validation_size=validation_size, test_size=test_size)

    assert first.validation_mae == second.validation_mae
    assert first.model_name == second.model_name
    bounds = [first.min_fitted_price, first.max_fitted_price]
    assert bounds == [second.min_fitted_price, second.max_fitted_price]
    assert first.scenarios(bounds, unit_cost=1) == second.scenarios(bounds, unit_cost=1)


@reproducible
@given(histories(), prices, prices)
def test_scenarios_respect_bounds_and_the_contribution_identity(history, price, unit_cost):
    rows, validation_size, test_size = history
    study = fit_demand(rows, validation_size=validation_size, test_size=test_size)
    if study.min_fitted_price <= price <= study.max_fitted_price:
        (scenario,) = study.scenarios([price], unit_cost=unit_cost)
        assert scenario.projected_units >= 0
        assert scenario.projected_contribution == (price - unit_cost) * scenario.projected_units
    else:
        with pytest.raises(ValueError, match="fitted price bounds"):
            study.scenarios([price], unit_cost=unit_cost)


@reproducible
@given(histories(), st.integers(-10, 10), st.integers(-10, 10))
def test_changing_units_rescales_results_exactly(history, price_power, units_power):
    # Powers of two only change exponents, so nothing may change beyond the scale.
    rows, validation_size, test_size = history
    price_scale, units_scale = 2.0**price_power, 2.0**units_power
    rescaled = [Observation(r.period, r.price * price_scale, r.units * units_scale) for r in rows]
    first = fit_demand(rows, validation_size=validation_size, test_size=test_size)
    second = fit_demand(rescaled, validation_size=validation_size, test_size=test_size)

    assert second.model_name == first.model_name
    assert second.test_mae == first.test_mae * units_scale
    (low,) = first.scenarios([first.min_fitted_price], unit_cost=0.5)
    (scaled,) = second.scenarios([second.min_fitted_price], unit_cost=0.5 * price_scale)
    assert scaled.projected_units == low.projected_units * units_scale
    assert scaled.projected_contribution == low.projected_contribution * price_scale * units_scale


@pytest.mark.parametrize("seed", range(10))
def test_recovers_known_demand_from_noisy_data(seed):
    # Mean demand is 120 - 7 * price with independent noise. Units stay far above zero.
    rng = Random(seed)
    noise = 4.0
    rows = observations(
        (price, 120 - 7 * price + rng.gauss(0, noise))
        for price in (rng.choice([8, 9, 10, 11, 12]) for _ in range(400))
    )
    study = fit_demand(rows, validation_size=50, test_size=50)
    assert study.model_name == "linear"
    assert study.test_mae < study.mean_baseline_test_mae

    fitted = [row.price for row in rows[:-50]]
    average = sum(fitted) / len(fitted)
    variation = sum((price - average) ** 2 for price in fitted)
    # Three predictions in ten studies, with a 1-in-1000 chance of any false alarm.
    z = NormalDist().inv_cdf(1 - 0.001 / (2 * 30))
    for scenario in study.scenarios([8, 10, 12], unit_cost=5):
        error = noise * sqrt(1 / len(fitted) + (scenario.price - average) ** 2 / variation)
        assert abs(scenario.projected_units - (120 - 7 * scenario.price)) <= z * error


def test_a_date_with_a_time_is_rejected():
    with pytest.raises(ValueError, match="calendar date"):
        Observation(datetime(2025, 1, 1, 12), 1, 1)


@pytest.mark.parametrize(
    "train_prices, train_units",
    [
        ([1e-170, 2e-170, 3e-170], [3, 2, 1]),  # Squared price differences underflow to zero.
        ([1.0, 1.0 + 2**-52, 1.0], [0, 1e300, 0]),  # The slope overflows.
    ],
)
def test_numerically_unusable_slopes_fall_back_to_the_mean(train_prices, train_units):
    pairs = list(zip(train_prices, train_units, strict=True))
    study = fit_demand(observations([*pairs, *pairs[:2]]), validation_size=1, test_size=1)
    assert study.model_name == "mean"
    assert [name for name, _ in study.validation_mae] == ["mean"]
