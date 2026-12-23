from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction

import numpy as np
import pytest

from autopricing import DemandStudy, Observation, fit_demand

PRICES = [8, 10, 9, 12, 11, 8, 10, 9]
UNITS = [64, 50, 57, 36, 43, 64, 50, 57]


def fit(prices, units) -> DemandStudy:
    start = date(2025, 1, 1)
    rows = [
        Observation(start + timedelta(days=index), price, quantity)
        for index, (price, quantity) in enumerate(zip(prices, units, strict=True))
    ]
    return fit_demand(rows, validation_size=2, test_size=2)


@pytest.mark.parametrize(
    "number", [Decimal, Fraction, np.uint8, np.uint16, np.int8, np.int64, np.float32, np.float64]
)
def test_every_real_number_type_gives_the_float_results(number):
    expected = fit(map(float, PRICES), map(float, UNITS))
    study = fit(map(number, PRICES), map(number, UNITS))

    assert study == expected
    # A price below unit cost must give a loss. Unsigned subtraction would wrap around.
    for prices, unit_cost in ([8, 10], 11), ([9], 0), ([12], 5):
        reference = expected.scenarios(map(float, prices), unit_cost=float(unit_cost))
        converted = [number(price) for price in prices]
        scenarios = study.scenarios(converted, unit_cost=number(unit_cost))
        batch = study.scenario_batch(converted, unit_cost=number(unit_cost))

        assert scenarios == reference
        assert batch.projected_contribution == tuple(s.projected_contribution for s in reference)
        for scenario in scenarios:
            assert type(scenario.price) is float
            assert type(scenario.projected_units) is float
            assert type(scenario.projected_contribution) is float


def test_price_below_cost_projects_a_loss_for_unsigned_prices():
    (scenario,) = fit(PRICES, UNITS).scenarios([np.uint8(8)], unit_cost=10)
    # Units follow 120 - 7 * price exactly, so (8 - 10) * 64.
    assert scenario.projected_contribution == pytest.approx(-128)


def test_decimal_prices_match_the_fitted_bounds_they_came_from():
    # Decimal("8.99") is below float(8.99), so comparing without conversion rejects it.
    study = fit([Decimal(price) + Decimal("0.99") for price in PRICES], UNITS)
    assert (study.min_fitted_price, study.max_fitted_price) == (8.99, 12.99)
    float_study = fit([price + 0.99 for price in PRICES], UNITS)
    for bound in "8.99", "12.99":
        (scenario,) = float_study.scenarios([Decimal(bound)], unit_cost=5)
        assert scenario.price == float(bound)


def test_float32_prices_keep_their_exact_value_unless_rounded():
    single = [np.float32(price + 0.99) for price in PRICES]
    study = fit(single, UNITS)
    assert study.max_fitted_price == float(np.float32(12.99)) < 12.99
    assert len(study.scenarios(single[:4], unit_cost=5)) == 4
    # The message shows the bound, so the cause is visible.
    with pytest.raises(ValueError, match="fitted price bounds, .* to 12.98999977"):
        study.scenarios([12.99], unit_cost=5)

    rounded = fit([round(float(price), 2) for price in single], UNITS)
    assert rounded.scenarios([12.99], unit_cost=5)[0].price == 12.99


@pytest.mark.parametrize("value", ["8", None, 8j])
def test_non_real_values_are_rejected(value):
    study = fit(PRICES, UNITS)
    with pytest.raises(TypeError):
        Observation(date(2025, 1, 1), value, 1)
    with pytest.raises(TypeError):
        Observation(date(2025, 1, 1), 1, value)
    with pytest.raises(TypeError):
        study.scenarios([value], unit_cost=1)
    with pytest.raises(TypeError):
        study.scenarios([10], unit_cost=value)


def test_floats_and_ints_are_kept_as_given():
    row = Observation(date(2025, 1, 1), 8, 64.0)
    assert (type(row.price), type(row.units)) == (int, float)
    (scenario,) = fit(PRICES, UNITS).scenarios([10], unit_cost=5)
    assert type(scenario.price) is int
