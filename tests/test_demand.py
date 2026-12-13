from datetime import date, timedelta

import pytest

from autopricing import Observation, fit_demand


def observations(prices: list[float], units: list[float]) -> list[Observation]:
    start = date(2025, 1, 1)
    return [
        Observation(start + timedelta(days=index), price, quantity)
        for index, (price, quantity) in enumerate(zip(prices, units, strict=True))
    ]


def test_evaluates_held_out_demand_and_projects_contribution():
    rows = observations([2, 4, 3, 5, 4, 3], [16, 12, 14, 10, 12, 14])
    study = fit_demand(rows, validation_size=2, test_size=1)

    assert study.model_name == "linear"
    assert study.first_validation_period == rows[3].period
    assert study.first_test_period == rows[5].period
    assert dict(study.validation_mae)["linear"] == pytest.approx(0)
    assert study.test_mae == pytest.approx(0)
    assert study.mean_baseline_test_mae == pytest.approx(1.2)
    (scenario,) = study.scenarios([4], unit_cost=2)
    assert scenario.projected_units == pytest.approx(12)
    assert scenario.projected_contribution == pytest.approx(24)


def test_final_test_data_does_not_influence_selection_refit_or_price_bounds():
    fit_rows = observations([2, 4, 3, 5], [16, 12, 14, 10])
    test_period = fit_rows[-1].period + timedelta(days=1)
    original = fit_demand(
        [*fit_rows, Observation(test_period, 3, 14)], validation_size=1, test_size=1
    )
    perturbed = fit_demand(
        [*fit_rows, Observation(test_period, 100, 500)], validation_size=1, test_size=1
    )

    assert original.validation_mae == perturbed.validation_mae
    assert original.model_name == perturbed.model_name
    assert original.test_mae != perturbed.test_mae
    assert original.scenarios([3], unit_cost=2) == perturbed.scenarios([3], unit_cost=2)
    with pytest.raises(ValueError, match="fitted price bounds"):
        perturbed.scenarios([100], unit_cost=2)


def test_constant_training_prices_only_evaluate_the_mean_baseline():
    rows = observations([2, 2, 3, 4], [0, 6, 6, 0])
    study = fit_demand(rows, validation_size=1, test_size=1)

    assert study.model_name == "mean"
    assert study.validation_mae == (("mean", 3.0),)
    assert study.test_mae == 4.0


def test_constant_decimal_prices_cannot_select_a_spurious_linear_model():
    rows = observations([0.10, 0.10, 0.10, 1.10, 0.10], [10, 10, 11, 53, 10])
    study = fit_demand(rows, validation_size=1, test_size=1)

    assert study.model_name == "mean"
    assert study.validation_mae == (("mean", 53 - 31 / 3),)
    assert study.test_mae == study.mean_baseline_test_mae == 11
    assert [s.projected_units for s in study.scenarios([0.10, 1.10], unit_cost=0)] == [21, 21]


def test_distinct_subcent_prices_remain_eligible_for_linear_fit():
    rows = observations([0.101, 0.102, 0.103, 0.102, 0.101], [12, 10, 8, 10, 12])
    study = fit_demand(rows, validation_size=1, test_size=1)

    assert dict(study.validation_mae)["linear"] == pytest.approx(0)


def test_ties_prefer_mean_and_linear_predictions_have_a_zero_floor():
    rows = observations([1, 2, 3, 4], [3, 3, 3, 3])
    assert fit_demand(rows, validation_size=1, test_size=1).model_name == "mean"

    rows = observations([1, 2, 3, 5, 2], [8, 4, 0, 0, 4])
    study = fit_demand(rows, validation_size=1, test_size=1)
    assert study.model_name == "linear"
    (scenario,) = study.scenarios([5], unit_cost=1)
    assert scenario.projected_units == 0


@pytest.mark.parametrize(
    "price, units", [(0, 1), (-1, 1), (float("inf"), 1), (1, -1), (1, float("nan"))]
)
def test_rejects_invalid_observations(price, units):
    with pytest.raises(ValueError):
        Observation(date(2025, 1, 1), price, units)


def test_rejects_reversed_or_duplicate_dates_invalid_splits_and_invalid_cost():
    rows = observations([2, 3, 4, 3], [1, 2, 3, 2])
    with pytest.raises(ValueError, match="strictly increasing"):
        fit_demand(reversed(rows), validation_size=1, test_size=1)
    with pytest.raises(ValueError, match="strictly increasing"):
        fit_demand([rows[0], *rows[:3]], validation_size=1, test_size=1)
    with pytest.raises(ValueError, match="positive integer"):
        fit_demand(rows, validation_size=True, test_size=1)
    with pytest.raises(ValueError, match="two training"):
        fit_demand(rows, validation_size=2, test_size=1)
    with pytest.raises(ValueError, match="unit_cost"):
        fit_demand(rows, validation_size=1, test_size=1).scenarios([2], unit_cost=-1)
