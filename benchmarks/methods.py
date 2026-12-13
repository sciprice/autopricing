"""Methods the benchmark harness fits and scores on identical data.

The harness owns the split, the prediction requests and every metric. A method sees
only the history block (training and validation periods, never the final test
block) and returns expected units per period for the prices the harness asks about.
A method may abstain on a price by returning ``None``; the harness reports that as
missing coverage rather than hiding it.

This module is benchmark code, not AutoPricing's public API. It uses only the
standard library and AutoPricing's public names.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from math import exp, fsum, isfinite, log
from statistics import StatisticsError, fmean, linear_regression
from typing import Literal, Protocol

from autopricing import DemandStudy, Observation, fit_demand

Details = dict[str, str | int | float | bool | None]


class MethodRejected(Exception):  # noqa: N818 - a result, not an error in the harness
    """The method declines to fit this history; ``str(error)`` gives the reason.

    It deliberately does not derive from ValueError, so programming errors in a
    method propagate instead of being recorded as results.
    """


@dataclass(frozen=True, slots=True)
class MethodInfo:
    """What a method estimates and which assumptions its projections need."""

    name: str
    kind: Literal["system-under-test", "baseline"]
    estimator: str
    zero_handling: str
    extrapolation: str
    identification: tuple[str, ...]
    references: tuple[str, ...] = ()

    def describe(self) -> dict:
        return {
            "name": self.name,
            "kind": self.kind,
            "estimator": self.estimator,
            "zero_handling": self.zero_handling,
            "extrapolation": self.extrapolation,
            "identification": list(self.identification),
            "references": list(self.references),
        }


class FittedMethod(Protocol):
    def predict(self, prices: tuple[float, ...]) -> tuple[float | None, ...]:
        """Expected units per period for each price, or None to abstain.

        Every price inside the history's price range must receive a finite,
        nonnegative number.
        """

    def details(self) -> Details:
        """JSON scalars that describe the fit, such as estimated coefficients."""


class Method(Protocol):
    info: MethodInfo

    def fit(self, history: tuple[Observation, ...], *, validation_size: int) -> FittedMethod:
        """Fit on chronological history rows, which never include the test block.

        ``validation_size`` is the number of trailing history periods a method may
        hold out for its own model selection. Raise ``MethodRejected`` when the
        history cannot identify the method.
        """


# --- AutoPricing ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AutoPricingFit:
    study: DemandStudy

    def predict(self, prices: tuple[float, ...]) -> tuple[float | None, ...]:
        low, high = self.study.min_fitted_price, self.study.max_fitted_price
        inside = [price for price in prices if low <= price <= high]
        projected = iter(self.study.scenario_batch(inside, unit_cost=0.0).projected_units)
        return tuple(next(projected) if low <= price <= high else None for price in prices)

    def details(self) -> Details:
        scores = dict(self.study.validation_mae)
        return {
            "selected_model": self.study.model_name,
            "validation_mae_mean": scores["mean"],
            "validation_mae_linear": scores.get("linear"),
        }


class AutoPricingMethod:
    """AutoPricing through its public API, fitted without the test block.

    ``fit_demand`` always reserves a final test block. Appending one zero-unit
    sentinel period after the history and reserving it as the test block makes
    ``fit_demand`` train, validate and refit on exactly the history rows. The
    harness checks on every run that this fit equals the official full-series fit.
    """

    info = MethodInfo(
        name="autopricing",
        kind="system-under-test",
        estimator=(
            "Mean or linear OLS of units on price, selected by validation MAE "
            "(the mean wins ties) and refitted on the history"
        ),
        zero_handling="Zero-unit periods are kept",
        extrapolation="Abstains outside the fitted price range",
        identification=(
            "Price is independent of unobserved demand shifters",
            "Expected units are constant or linear in price",
            "One stationary demand curve over history and test",
            "Observed units equal demand, with no stockouts or censoring",
        ),
    )

    def fit(self, history: tuple[Observation, ...], *, validation_size: int) -> AutoPricingFit:
        if not history:
            raise MethodRejected("the history is empty")
        last = history[-1]
        sentinel = Observation(last.period + timedelta(days=1), last.price, 0.0)
        try:
            study = fit_demand((*history, sentinel), validation_size=validation_size, test_size=1)
        except ValueError as error:
            raise MethodRejected(str(error)) from None
        return AutoPricingFit(study)


# --- Log-log OLS ----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LogLogOLSFit:
    log_intercept: float
    elasticity: float
    smearing_factor: float
    fitted_periods: int
    excluded_zero_periods: int

    def predict(self, prices: tuple[float, ...]) -> tuple[float | None, ...]:
        return tuple(self._predict(price) for price in prices)

    def _predict(self, price: float) -> float | None:
        try:
            units = self.smearing_factor * exp(self.log_intercept + self.elasticity * log(price))
        except (OverflowError, ValueError):
            return None
        return units if isfinite(units) else None

    def details(self) -> Details:
        return {
            "log_intercept": self.log_intercept,
            "elasticity": self.elasticity,
            "smearing_factor": self.smearing_factor,
            "fitted_periods": self.fitted_periods,
            "excluded_zero_periods": self.excluded_zero_periods,
        }


class LogLogOLS:
    """Constant-elasticity demand: OLS of log units on log price, positive units only.

    Predictions use Duan's smearing estimate, because exp of the mean log
    understates the mean. Zero-unit periods cannot enter the logarithm; they are
    dropped and counted, so the fit describes demand given positive sales and
    overstates expected units when zeros are frequent.
    """

    info = MethodInfo(
        name="log-log-ols",
        kind="baseline",
        estimator=(
            "OLS of log units on log price over the whole history, "
            "with Duan smearing retransformation"
        ),
        zero_handling="Zero-unit periods are dropped and counted",
        extrapolation="Predicts at any positive price",
        identification=(
            "Price is independent of unobserved demand shifters",
            "Expected units follow A times price to the power b (constant elasticity)",
            "One stationary demand curve over history and test",
            "Observed units equal demand, with no stockouts or censoring",
            "Log-scale errors are independent of price",
        ),
        references=(
            "Duan (1983), Journal of the American Statistical Association 78(383):605-610",
            "Santos Silva and Tenreyro (2006), Review of Economics and Statistics 88(4):641-658",
        ),
    )

    def fit(self, history: tuple[Observation, ...], *, validation_size: int) -> LogLogOLSFit:
        positive = [row for row in history if row.units > 0]
        if len(positive) < 2:
            raise MethodRejected("fewer than two periods with positive units")
        if all(row.price == positive[0].price for row in positive):
            raise MethodRejected("positive units were observed at only one price")
        log_prices = [log(row.price) for row in positive]
        log_units = [log(row.units) for row in positive]
        try:
            elasticity, log_intercept = linear_regression(log_prices, log_units)
        except StatisticsError:
            raise MethodRejected("log prices do not vary") from None
        try:
            smearing = fmean(
                exp(y - (log_intercept + elasticity * x))
                for x, y in zip(log_prices, log_units, strict=True)
            )
        except OverflowError:
            smearing = float("inf")
        if not all(map(isfinite, (elasticity, log_intercept, smearing))):
            raise MethodRejected("log-log estimates are not finite")
        fitted = LogLogOLSFit(
            log_intercept=log_intercept,
            elasticity=elasticity,
            smearing_factor=smearing,
            fitted_periods=len(positive),
            excluded_zero_periods=len(history) - len(positive),
        )
        # The prediction is monotone in log price, so the history's extreme prices
        # bound it over the whole range the harness may ask about.
        prices = [row.price for row in history]
        if None in fitted.predict((min(prices), max(prices))):
            raise MethodRejected("log-log predictions overflow inside the history price range")
        return fitted


# --- Poisson pseudo-maximum likelihood ------------------------------------------


@dataclass(frozen=True, slots=True)
class PoissonPMLFit:
    log_intercept: float
    elasticity: float
    iterations: int
    fitted_periods: int
    zero_periods: int

    def predict(self, prices: tuple[float, ...]) -> tuple[float | None, ...]:
        return tuple(self._predict(price) for price in prices)

    def _predict(self, price: float) -> float | None:
        try:
            units = exp(self.log_intercept + self.elasticity * log(price))
        except (OverflowError, ValueError):
            return None
        return units if isfinite(units) else None

    def details(self) -> Details:
        return {
            "log_intercept": self.log_intercept,
            "elasticity": self.elasticity,
            "iterations": self.iterations,
            "fitted_periods": self.fitted_periods,
            "zero_periods": self.zero_periods,
        }


def _poisson_log_likelihood(alpha: float, beta: float, x: list[float], y: list[float]) -> float:
    """Poisson log-likelihood without the terms that do not depend on the parameters."""
    try:
        return fsum(
            yi * (alpha + beta * xi) - exp(alpha + beta * xi) for xi, yi in zip(x, y, strict=True)
        )
    except OverflowError:
        return -float("inf")


class PoissonPML:
    """Constant-elasticity demand fitted by Poisson pseudo-maximum likelihood.

    Solves sum (units - mu) = 0 and sum (units - mu) log price = 0 with
    mu = exp(a + b log price), keeping zero-unit periods. The estimator is consistent
    for the elasticity whenever the expected units follow A times price to the power
    b, whatever the distribution of units, including many zeros.
    """

    MAX_ITERATIONS = 100
    # Full Newton steps below this tolerance, relative to the parameters, end the search.
    TOLERANCE = 1e-10
    # On ill-conditioned histories rounding keeps the steps above TOLERANCE. The search
    # also ends once steps below STALL stop shrinking and the likelihood gain they
    # promise is below NOISE relative to its magnitude: no further digit can be gained.
    STALL = 1e-5
    NOISE = 1e-13

    info = MethodInfo(
        name="ppml",
        kind="baseline",
        estimator=(
            "Poisson pseudo-maximum likelihood of units on log price over the whole "
            "history (Newton's method with step halving)"
        ),
        zero_handling="Zero-unit periods are kept",
        extrapolation="Predicts at any positive price",
        identification=(
            "Price is independent of unobserved demand shifters",
            "Expected units follow A times price to the power b (constant elasticity)",
            "One stationary demand curve over history and test",
            "Observed units equal demand, with no stockouts or censoring",
        ),
        references=(
            "Gourieroux, Monfort and Trognon (1984), Econometrica 52(3):701-720",
            "Santos Silva and Tenreyro (2006), Review of Economics and Statistics 88(4):641-658",
            "Santos Silva and Tenreyro (2010), Economics Letters 107(2):310-312",
        ),
    )

    def fit(self, history: tuple[Observation, ...], *, validation_size: int) -> PoissonPMLFit:
        _check_ppml_existence(history)

        # Center log prices and divide units by their maximum, so sums neither overflow
        # nor underflow whatever the scale of units. The estimates are equivariant, so
        # the scaling is undone exactly on the log scale at the end.
        log_prices = [log(row.price) for row in history]
        center = fsum(log_prices) / len(log_prices)
        x = [value - center for value in log_prices]
        unit_scale = float(max(row.units for row in history))
        y = [float(row.units) / unit_scale for row in history]
        total = fsum(y)

        alpha, beta = log(total / len(y)), 0.0
        current = _poisson_log_likelihood(alpha, beta, x, y)
        previous_size = float("inf")
        for iteration in range(1, self.MAX_ITERATIONS + 1):  # noqa: B007 - reported below
            mu = [exp(alpha + beta * xi) for xi in x]
            gradient = (
                fsum(yi - mi for yi, mi in zip(y, mu, strict=True)),
                fsum((yi - mi) * xi for xi, yi, mi in zip(x, y, mu, strict=True)),
            )
            h00 = fsum(mu)
            h01 = fsum(mi * xi for xi, mi in zip(x, mu, strict=True))
            h11 = fsum(mi * xi * xi for xi, mi in zip(x, mu, strict=True))
            determinant = h00 * h11 - h01 * h01
            if not (isfinite(determinant) and determinant > 0):
                raise MethodRejected("the Poisson information matrix is singular")
            step_alpha = (h11 * gradient[0] - h01 * gradient[1]) / determinant
            step_beta = (h00 * gradient[1] - h01 * gradient[0]) / determinant
            # Convergence is judged on the full Newton step, before any damping, so a
            # step shortened by the line search cannot pass for convergence.
            size = max(abs(step_alpha), abs(step_beta))
            magnitude = 1 + max(abs(alpha), abs(beta))
            noise = self.NOISE * (abs(current) + total)
            stalled = (
                size <= self.STALL * magnitude
                and size > previous_size / 2
                and gradient[0] * step_alpha + gradient[1] * step_beta <= noise
            )
            converged = size <= self.TOLERANCE * magnitude or stalled
            previous_size = size
            # Accept a step unless it lowers the likelihood by more than rounding noise;
            # near the optimum this lets Newton take full steps the likelihood cannot
            # resolve, while far from it the step halving still guarantees progress.
            floor = current - noise
            scale = 1.0
            for _ in range(60):
                candidate = _poisson_log_likelihood(
                    alpha + scale * step_alpha, beta + scale * step_beta, x, y
                )
                if candidate >= floor:
                    break
                scale /= 2
            else:
                raise MethodRejected("Poisson pseudo-likelihood did not improve")
            alpha, beta = alpha + scale * step_alpha, beta + scale * step_beta
            current = candidate
            if converged:
                break
        else:
            raise MethodRejected("Poisson pseudo-likelihood did not converge")

        fitted = PoissonPMLFit(
            log_intercept=alpha - beta * center + log(unit_scale),
            elasticity=beta,
            iterations=iteration,
            fitted_periods=len(history),
            zero_periods=len(history) - sum(row.units > 0 for row in history),
        )
        prices = [row.price for row in history]
        if not all(map(isfinite, (fitted.log_intercept, fitted.elasticity))) or None in (
            fitted.predict((min(prices), max(prices)))
        ):
            raise MethodRejected("Poisson predictions overflow inside the history price range")
        return fitted


def _check_ppml_existence(history: tuple[Observation, ...]) -> None:
    """Reject histories for which the Poisson estimates do not exist.

    With an intercept and log price, the estimates exist exactly when no direction in
    the parameters keeps raising the likelihood (Santos Silva and Tenreyro, 2010). That
    needs some positive units, and either positive units at two or more prices or, when
    all positive units share one price, zero-unit periods both below and above it.
    """
    positive_prices = {row.price for row in history if row.units > 0}
    if not positive_prices:
        raise MethodRejected("no period has positive units")
    if len(positive_prices) == 1:
        (only,) = positive_prices
        zero_prices = [row.price for row in history if row.units == 0]
        if not (any(p < only for p in zero_prices) and any(p > only for p in zero_prices)):
            raise MethodRejected(
                "positive units were observed at only one price, without zero-unit "
                "periods on both sides of it"
            )


AUTOPRICING = AutoPricingMethod()
BASELINES: tuple[Method, ...] = (LogLogOLS(), PoissonPML())
