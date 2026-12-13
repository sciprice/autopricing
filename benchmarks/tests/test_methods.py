import json
import re
from datetime import date, timedelta
from math import cosh, e, exp, log

import pytest

from autopricing import Observation, fit_demand
from benchmarks.evaluate import price_grid
from benchmarks.methods import AUTOPRICING, BASELINES, LogLogOLS, MethodRejected, PoissonPML
from benchmarks.synthetic import SCENARIOS

NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def history(prices, units):
    start = date(2025, 1, 1)
    return tuple(
        Observation(start + timedelta(days=index), price, quantity)
        for index, (price, quantity) in enumerate(zip(prices, units, strict=True))
    )


def fit_log_log(prices, units):
    return LogLogOLS().fit(history(prices, units), validation_size=1)


def test_log_log_ols_matches_hand_calculation():
    # Residuals are +log 2 and -log 2 at each price, so the smearing factor is
    # (2 + 1/2) / 2 = cosh(log 2) = 1.25 and the line passes through the origin.
    fitted = fit_log_log([1, 1, e, e], [2, 0.5, 2 * exp(-2), 0.5 * exp(-2)])

    assert fitted.elasticity == pytest.approx(-2, rel=1e-12)
    assert fitted.log_intercept == pytest.approx(0, abs=1e-12)
    assert fitted.smearing_factor == pytest.approx(cosh(log(2)), rel=1e-12) == 1.25
    assert fitted.predict((1.0,)) == pytest.approx((1.25,), rel=1e-12)
    assert (fitted.fitted_periods, fitted.excluded_zero_periods) == (4, 0)


def test_log_log_ols_recovers_noiseless_constant_elasticity():
    prices = [5.0 + 0.5 * index for index in range(21)]

    def truth(price):
        return 40 * (price / 10) ** -2.5

    fitted = fit_log_log(prices, [truth(price) for price in prices])

    assert fitted.elasticity == pytest.approx(-2.5, rel=1e-12)
    assert fitted.smearing_factor == pytest.approx(1, abs=1e-12)
    for price in (4.0, 5.0, 10.0, 15.0, 16.0):
        assert fitted.predict((price,))[0] == pytest.approx(truth(price), rel=1e-12)


def test_log_log_ols_dropping_zeros_overstates_group_means():
    fitted = fit_log_log([1, 1, 2, 2], [0, 2, 0, 1])

    assert fitted.elasticity == pytest.approx(-1, rel=1e-12)
    assert fitted.excluded_zero_periods == 2
    # True group means are 1.0 and 0.5: the fit describes demand given a sale.
    assert fitted.predict((1.0, 2.0)) == pytest.approx((2.0, 1.0), rel=1e-12)


def test_log_log_ols_excludes_zero_units_and_counts_them():
    prices, units = [8, 9, 10, 11, 12], [30, 26, 21, 19, 15]
    base = fit_log_log(prices, units)
    padded = fit_log_log([*prices, 9.5, 10.5, 11.5], [*units, 0, 0, 0])

    assert (padded.log_intercept, padded.elasticity, padded.smearing_factor) == (
        base.log_intercept,
        base.elasticity,
        base.smearing_factor,
    )
    assert padded.excluded_zero_periods == 3


@pytest.mark.parametrize(
    ("prices", "units", "message"),
    [
        ([8, 9, 10], [0, 0, 0], "fewer than two periods"),
        ([8, 9, 10], [0, 4, 0], "fewer than two periods"),
        ([8, 9, 9, 10], [0, 4, 5, 0], "only one price"),
    ],
)
def test_log_log_ols_rejects_unidentified_histories(prices, units, message):
    with pytest.raises(MethodRejected, match=message):
        fit_log_log(prices, units)


def test_method_rejected_is_not_a_value_error():
    assert not issubclass(MethodRejected, ValueError)


def test_method_info_is_json_safe():
    names = []
    for method in (AUTOPRICING, *BASELINES):
        described = method.info.describe()
        text = json.dumps(described, allow_nan=False, ensure_ascii=False)
        assert "\\" not in text
        assert not any(ord(character) < 32 for character in text)
        assert NAME.match(described["name"])
        names.append(described["name"])
    assert len(set(names)) == len(names)


def test_autopricing_adapter_matches_official_fit():
    for scenario in SCENARIOS:
        for seed in range(5):
            rows = scenario.generate(seed).observations
            official = fit_demand(
                rows, validation_size=scenario.validation_size, test_size=scenario.test_size
            )
            history_rows = rows[: -scenario.test_size]
            fitted = AUTOPRICING.fit(history_rows, validation_size=scenario.validation_size)
            study = fitted.study
            low, high = official.min_fitted_price, official.max_fitted_price
            grid = price_grid(low, high, 21)

            assert study.model_name == official.model_name
            assert (study.min_fitted_price, study.max_fitted_price) == (low, high)
            expected = official.scenario_batch(grid, unit_cost=0.0).projected_units
            assert fitted.predict(tuple(grid)) == expected
            outside = (low - 0.01, high + 0.01)
            assert fitted.predict(outside) == (None, None)


def test_autopricing_adapter_reports_rejection():
    rows = history([10, 10, 10, 10], [5, 6, 7, 8])
    with pytest.raises(MethodRejected, match="at least two training periods"):
        AUTOPRICING.fit(rows, validation_size=3)


def fit_ppml(prices, units):
    return PoissonPML().fit(history(prices, units), validation_size=1)


def test_ppml_reproduces_group_means_with_two_prices():
    # With two distinct prices the model is saturated, so the Poisson estimates
    # reproduce each price's mean exactly, zeros included: 1.0 at p=1 and 0.5 at p=e.
    fitted = fit_ppml([1, 1, e, e], [0, 2, 0, 1])

    assert fitted.elasticity == pytest.approx(-log(2), rel=1e-12)
    assert fitted.log_intercept == pytest.approx(0, abs=1e-12)
    assert fitted.predict((1.0, e)) == pytest.approx((1.0, 0.5), rel=1e-12)
    assert (fitted.fitted_periods, fitted.zero_periods) == (4, 2)
    # Log-log OLS drops the zeros and overstates the same group means twofold.
    assert fit_log_log([1, 1, e, e], [0, 2, 0, 1]).predict((1.0,)) == pytest.approx((2.0,))


def test_ppml_recovers_noiseless_constant_elasticity():
    prices = [5.0 + 0.5 * index for index in range(21)]

    def truth(price):
        return 40 * (price / 10) ** -2.5

    fitted = fit_ppml(prices, [truth(price) for price in prices])

    assert fitted.elasticity == pytest.approx(-2.5, rel=1e-10)
    for price in (4.0, 5.0, 10.0, 15.0, 16.0):
        assert fitted.predict((price,))[0] == pytest.approx(truth(price), rel=1e-10)


def test_ppml_is_invariant_to_the_scale_of_units():
    prices, units = [8, 9, 10, 11, 12, 9.5], [30, 0, 21, 19, 15, 0]
    base = fit_ppml(prices, units)
    scaled = fit_ppml(prices, [1000 * u for u in units])

    assert scaled.elasticity == pytest.approx(base.elasticity, rel=1e-10)
    assert scaled.log_intercept == pytest.approx(base.log_intercept + log(1000), rel=1e-10)


def test_ppml_satisfies_its_score_equations():
    prices = [4 + (index % 7) for index in range(40)]
    units = [(index * 7919) % 5 for index in range(40)]
    fitted = fit_ppml(prices, units)
    predicted = fitted.predict(tuple(prices))
    residuals = [u - m for u, m in zip(units, predicted, strict=True)]

    assert sum(residuals) == pytest.approx(0, abs=1e-9)
    assert sum(r * log(p) for r, p in zip(residuals, prices, strict=True)) == pytest.approx(
        0, abs=1e-9
    )
    assert fit_ppml(prices, units) == fitted


@pytest.mark.parametrize(
    ("prices", "units", "message"),
    [
        ([8, 9, 10], [0, 0, 0], "no period has positive units"),
        ([8, 9, 9, 10], [0, 4, 5, 0], "only one price"),
        ([8, 8, 8], [1, 2, 3], "only one price"),
    ],
)
def test_ppml_rejects_histories_without_an_estimate(prices, units, message):
    with pytest.raises(MethodRejected, match=message):
        fit_ppml(prices, units)
