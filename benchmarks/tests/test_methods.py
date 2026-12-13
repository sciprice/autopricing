import json
import re
from datetime import date, timedelta
from math import cosh, e, exp, log
from random import Random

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


@pytest.mark.parametrize("factor", [1e-300, 1e-162, 1e-3, 1e3, 1e154, 1e300])
def test_ppml_is_invariant_to_the_scale_of_units(factor):
    # Poisson estimates are scale-equivariant: multiplying units by a factor shifts the
    # log intercept by its logarithm and leaves the elasticity unchanged, at any scale.
    prices, units = [8, 9, 10, 11, 12, 9.5], [30, 0, 21, 19, 15, 0]
    base = fit_ppml(prices, units)
    scaled = fit_ppml(prices, [factor * u for u in units])

    assert scaled.elasticity == pytest.approx(base.elasticity, rel=1e-12)
    assert scaled.log_intercept == pytest.approx(base.log_intercept + log(factor), rel=1e-12)


def test_ppml_fits_units_at_the_limits_of_floating_point():
    # Unscaled sums of these units overflow or underflow.
    assert fit_ppml([1.0, 2.0], [1e308, 1e308]).elasticity == 0.0
    tiny = fit_ppml([1.0, 2.0, 3.0, 3.0, 3.0], [5e-324, 5e-324, 0, 0, 0])
    assert tiny.predict((1.0, 2.0)) == pytest.approx((5e-324, 5e-324), abs=1e-323)
    # Here the fitted curve exceeds the largest float at a price inside the history.
    with pytest.raises(MethodRejected, match="overflow inside the history price range"):
        fit_ppml([1, 0.001, 100], [1e308, 1, 1.7e308])


def test_ppml_converges_when_prices_barely_vary():
    rng = Random(0)
    prices = [rng.choice([199.99, 200.0, 200.01]) for _ in range(60)]
    units = [rng.randint(40, 60) for _ in range(60)]
    fitted = fit_ppml(prices, units)
    mu = fitted.predict(tuple(prices))

    # Score equations, relative to total units.
    residuals = [u - m for u, m in zip(units, mu, strict=True)]
    assert abs(sum(residuals)) / sum(units) < 1e-9
    assert abs(sum(r * log(p / 200) for r, p in zip(residuals, prices, strict=True))) < 1e-9


# References from Newton's method in 60-digit decimal arithmetic. Each case defeats one
# simpler solver; the tolerance reflects how well floating point pins down the answer.
@pytest.mark.parametrize(
    ("prices", "units", "elasticity", "rel"),
    [
        # A line search that rejects likelihood losses at rounding level stops about 3e-9
        # short here, judging convergence on a step it has shortened.
        (
            [0.42, 0.32, 0.76, 0.36, 39.72, 1.81, 1.08],
            [0, 100000, 0, 0, 1, 1000, 5],
            -16.4999169953610003,
            1e-13,
        ),
        (
            [50, 1.0001, 50, 1, 1, 1, 1.0001, 1],
            [3, 1000000, 3, 1000000, 3, 1000000, 0, 3],
            -3.07334379436154201,
            1e-12,
        ),
        # Nearly separated: judging convergence on the damped step never finishes here.
        ([1.81, 1.81, 0.32, 0.36], [1e9, 1e3, 1, 0], 12.4954475230439838, 1e-8),
        # Rounding keeps Newton steps above the tolerance; only the stall rule ends it.
        ([21.6, 0.74, 0.74, 2.08], [1, 0, 1e11, 0], -22.69258594773573, 1e-6),
        # A steep ridge where the likelihood gain per step is below rounding noise: the
        # stall rule must not fire while steps are still large.
        ([3, 2, 1], [1e16, 0, 1], 88.40364432790608, 1e-9),
    ],
)
def test_ppml_matches_high_precision_references(prices, units, elasticity, rel):
    assert fit_ppml(prices, units).elasticity == pytest.approx(elasticity, rel=rel)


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


def test_ppml_fits_one_positive_price_with_zeros_on_both_sides():
    # All positive units share price 9, but zeros at 8 and 10 bound the likelihood: the
    # profile score u exp(b u) + v exp(b v) = 0, with u = log(8/9) and v = log(10/9),
    # gives b = log(-u / v) / (v - u).
    u, v = log(8 / 9), log(10 / 9)
    fitted = fit_ppml([8, 9, 9, 10], [0, 4, 5, 0])

    assert fitted.elasticity == pytest.approx(log(-u / v) / (v - u), rel=1e-12)
    # The fitted units still match the total, as the intercept score requires.
    assert sum(fitted.predict((8.0, 9.0, 9.0, 10.0))) == pytest.approx(9, rel=1e-12)


@pytest.mark.parametrize(
    ("prices", "units", "message"),
    [
        ([8, 9, 10], [0, 0, 0], "no period has positive units"),
        ([8, 8, 8], [1, 2, 3], "only one price"),
        ([8, 9, 9], [0, 4, 5], "only one price"),
        ([9, 9, 10], [4, 5, 0], "only one price"),
        ([8, 9, 9, 9], [0, 4, 5, 0], "only one price"),
    ],
)
def test_ppml_rejects_histories_without_an_estimate(prices, units, message):
    # Zeros only on one side of the single positive price let the elasticity diverge.
    with pytest.raises(MethodRejected, match=message):
        fit_ppml(prices, units)
