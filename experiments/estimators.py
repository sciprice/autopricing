# /// script
# requires-python = ">=3.13,<3.14"
# dependencies = [
#   "scipy>=1.15,<2", "numpy>=2,<3", "scikit-learn>=1.6,<2",
#   "statsmodels>=0.14,<1", "threadpoolctl>=3,<4",
# ]
# ///
"""Synthetic recovery benchmark. Run with uv run --locked --script experiments/estimators.py."""

import sys
import warnings
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import scipy
import sklearn
import statsmodels
import statsmodels.api as sm
from scipy.optimize import least_squares, minimize
from scipy.special import gammaln, pdtrc
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import PoissonRegressor
from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]
from autopricing import Observation, fit_demand  # noqa: E402
from benchmarks.methods import AutoPricingMethod, LogLogOLS, MethodRejected, PoissonPML  # noqa: E402

CASES = {
    "Open": (20, -1.5, None),
    "Cap 23": (20, -1.5, 23),
    "Cap 16": (20, -1.5, 16),
    "Overdispersed": (20, -1.5, 23),
    "Low": (1, -1.5, 2),
    "Flat": (20, 0, 23),
}
DAYS = [date(2025, 1, 1) + timedelta(days=i) for i in range(100)]
GRID = (8.0, 9.0, 10.0, 11.0, 12.0)
XGRID = np.log(np.array(GRID) / 10)
NAMES = ("AutoPricing", "Log-log OLS", "Repo PPML", "scikit-learn", "statsmodels", "SciPy censored")


def generate(case, seed):
    level, elasticity, cap = CASES[case]
    rng = np.random.default_rng([43, seed])
    prices = rng.permuted(np.tile(GRID, (24, 1)), axis=1).ravel()
    truth = level * (prices / 10) ** elasticity
    intensity = truth
    if case == "Overdispersed":
        intensity = truth * rng.gamma(5, 0.2, len(truth))
    demand = rng.poisson(intensity)
    sales = demand[:100] if cap is None else np.minimum(demand[:100], cap)
    return prices[:100], sales, prices[100:], truth[100:], demand[100:]


def history(prices, sales):
    return tuple(
        Observation(day, float(p), int(y)) for day, p, y in zip(DAYS, prices, sales, strict=True)
    )


def selected(rows):
    fit = AutoPricingMethod().fit(rows, validation_size=20)
    pred = np.array(fit.predict(GRID), dtype=float)
    if not np.isfinite(pred).all() or pred[2] <= 0:
        raise MethodRejected("undefined elasticity")
    # Both selectable curves are affine around the reference price.
    return pred, 5 * (pred[3] - pred[1]) / pred[2], fit.study.model_name == "mean"


def logfit(rows):
    return LogLogOLS().fit(rows, validation_size=20)


def bootstrap(prices, sales, seed):
    # Preserve both the randomized price design and the chronological selection boundary.
    rng = np.random.default_rng([44, seed])
    samples = np.empty((99, 100), dtype=int)
    for block in (np.arange(80), np.arange(80, 100)):
        for price in GRID:
            idx = block[prices[block] == price]
            samples[:, idx] = rng.choice(idx, (len(samples), len(idx)))
    draws = [[], []]
    for y in sales[samples]:
        rows = history(prices, y)
        for i, method in enumerate((selected, logfit)):
            try:
                fit = method(rows)
                draws[i].append(fit[1] if i == 0 else fit.elasticity)
            except MethodRejected:
                continue
    return [np.percentile(d, [2.5, 97.5]) if len(d) == 99 else None for d in draws]


def likelihood(theta, x, y, hit):
    eta = x @ theta
    mu = np.exp(eta)
    ll = y * eta - mu - gammaln(y + 1)
    score = y - mu
    info = mu.copy()
    if hit.any():
        c = y[hit]
        tail = pdtrc(c - 1, mu[hit])
        # d log P(Y >= c) / d log(mu) = c P(Y = c) / P(Y >= c).
        r = c * np.exp(ll[hit]) / tail
        ll[hit] = np.log(tail)
        score[hit] = r
        info[hit] = r * (mu[hit] + r - c)
    return ll.sum(), score, info


def censored(x, y, hit):
    if hit.all() or y.sum() == 0 or np.ptp(x[:, 1]) == 0:
        raise MethodRejected("unidentified likelihood")

    def objective(theta):
        ll, score, _ = likelihood(theta, x, y, hit)
        return -ll / len(y), -(x.T @ score) / len(y)

    result = minimize(
        objective,
        [np.log(y.mean()), 0],
        jac=True,
        method="L-BFGS-B",
        bounds=[(-8, 8), (-15, 15)],
        options={"gtol": 1e-10, "ftol": 1e-15},
    )
    a, b = result.x
    if (
        not result.success
        or not np.isfinite(result.fun)
        or max(abs(result.jac)) > 1e-6
        or abs(a) >= 7.999
        or abs(b) >= 14.999
    ):
        # A line search can stop near the solution. Independently solve both
        # score equations, retaining the same domain and score checks.
        def jacobian(theta):
            _, _, info = likelihood(theta, x, y, hit)
            return x.T @ (info[:, None] * x) / len(y)

        retry = least_squares(
            lambda theta: objective(theta)[1],
            [np.log(y.mean()), 0],
            jac=jacobian,
            bounds=([-8, -15], [8, 15]),
            gtol=1e-12,
            ftol=1e-12,
            xtol=1e-12,
        )
        a, b = retry.x
        if (
            not retry.success
            or not np.isfinite(retry.fun).all()
            or max(abs(retry.fun)) > 1e-6
            or abs(a) >= 7.999
            or abs(b) >= 14.999
            or np.linalg.eigvalsh(jacobian(retry.x)).min() <= 0
        ):
            raise MethodRejected("censored score solve failed or reached bound")
        print("Retried score equations", file=sys.stderr)
        return retry.x
    return result.x


def intervals(theta, x, y, hit):
    _, score, info = likelihood(theta, x, y, hit)
    bread = np.linalg.inv(x.T @ (info[:, None] * x))
    influence = (x @ bread[:, 1]) * score
    se = np.sqrt([bread[1, 1], influence @ influence])
    return theta[1] + 1.95996398454 * np.outer(se, [-1, 1])


def fit_all(prices, y, hit, seed):
    rows = history(prices, y)
    x = np.column_stack([np.ones(len(y)), np.log(prices / 10)])
    ordinary = np.zeros(len(y), dtype=bool)
    boot = bootstrap(prices, y, seed)
    results = {}
    for name in NAMES:
        try:
            is_mean = False
            if name == "AutoPricing":
                pred, beta, is_mean = selected(rows)
                ci = [boot[0]]
            elif name == "Log-log OLS":
                model = logfit(rows)
                pred, beta = np.array(model.predict(GRID)), model.elasticity
                ci = [boot[1]]
            else:
                if name == "Repo PPML":
                    model = PoissonPML().fit(rows, validation_size=20)
                    theta = np.array([np.log(model.predict((10.0,))[0]), model.elasticity])
                elif name == "scikit-learn":
                    model = PoissonRegressor(alpha=0, tol=1e-10, solver="newton-cholesky").fit(
                        x[:, 1:], y
                    )
                    theta = np.array([model.intercept_, model.coef_[0]])
                elif name == "statsmodels":
                    model = sm.GLM(y, x, family=sm.families.Poisson()).fit(tol=1e-12)
                    if not model.converged:
                        raise MethodRejected("GLM did not converge")
                    theta = model.params
                else:
                    theta = censored(x, y, hit)
                beta = theta[1]
                pred = np.exp(theta[0] + beta * XGRID)
                if name == "Repo PPML":
                    external = model.predict(GRID)
                elif name == "scikit-learn":
                    external = model.predict(XGRID[:, None])
                elif name == "statsmodels":
                    external = model.predict(np.column_stack([np.ones(5), XGRID]))
                else:
                    external = pred
                np.testing.assert_allclose(pred, external, rtol=1e-10, atol=1e-10)
                ci = intervals(theta, x, y, hit if name == "SciPy censored" else ordinary)
                if name == "statsmodels":
                    np.testing.assert_allclose(ci[0], model.conf_int()[1], rtol=1e-6, atol=1e-7)
            if not np.isfinite(pred).all():
                raise MethodRejected("nonfinite forecast")
            results[name] = (pred, beta, ci, is_mean)
        except (MethodRejected, ConvergenceWarning, np.linalg.LinAlgError):
            continue
    return results


def experiment(task):
    case, seed = task
    _, beta, cap = CASES[case]
    prices, y, test, truth, latent = generate(case, seed)
    hit = np.zeros(len(y), dtype=bool) if cap is None else y == cap
    fits = fit_all(prices, y, hit, seed)
    metrics = {}
    for name, (pred, b, ci, is_mean) in fits.items():
        forecast = pred[test.astype(int) - 8]
        values = [
            abs(forecast - truth).mean(),
            abs(forecast - latent).mean(),
            b - beta,
            abs(b - beta),
            b >= 0 if beta < 0 else np.nan,
            is_mean,
        ]
        for interval in ci:
            if interval is None:
                values.extend([np.nan, np.nan])
            else:
                lo, hi = interval
                if not np.isfinite([lo, hi]).all() or lo > hi:
                    raise ValueError("Invalid interval")
                values.extend([lo <= beta <= hi, hi - lo])
        metrics[name] = values
    checks = []
    if "Repo PPML" in fits:
        for name in ("scikit-learn", "statsmodels", "SciPy censored"):
            if name in fits and (name != "SciPy censored" or cap is None):
                checks.append(abs(fits[name][1] - fits["Repo PPML"][1]))
                np.testing.assert_allclose(
                    fits[name][0], fits["Repo PPML"][0], rtol=1e-6, atol=1e-7
                )
                np.testing.assert_allclose(
                    fits[name][1], fits["Repo PPML"][1], rtol=1e-6, atol=1e-7
                )
    return hit.mean(), (y == 0).mean(), metrics, checks


def checks():
    x = np.column_stack((np.ones(3), [-0.2, 0, 0.2]))
    y = np.array([4, 2, 0])
    hit = np.array([True, False, False])
    point = np.array([np.log(3), -1.5])
    _, score, info = likelihood(point, x, y, hit)
    h = 1e-5
    plus = likelihood(point + [h, 0], x, y, hit)
    minus = likelihood(point - [h, 0], x, y, hit)
    np.testing.assert_allclose((plus[0] - minus[0]) / (2 * h), score.sum(), rtol=1e-7, atol=1e-8)
    np.testing.assert_allclose((minus[1] - plus[1]) / (2 * h), info, rtol=1e-7, atol=1e-8)
    for design, sales, flags in [
        (x, y, np.ones(3, bool)),
        (x, y * 0, hit * False),
        (x * 0, y, hit),
    ]:
        try:
            censored(design, sales, flags)
        except MethodRejected:
            continue
        raise ValueError("Expected rejection")
    prices = np.tile(GRID, 20)
    rows = history(prices, 50 - 3 * prices)
    for units in (0, 10000):
        suffix = tuple(
            Observation(DAYS[-1] + timedelta(days=i + 1), 100 + units, units) for i in range(20)
        )
        study = fit_demand(rows + suffix, validation_size=20, test_size=20)
        np.testing.assert_array_equal(
            study.scenario_batch(GRID, unit_cost=0).projected_units, selected(rows)[0]
        )
    _, elasticity, _ = selected(rows)
    np.testing.assert_allclose(elasticity, -1.5, rtol=0, atol=1e-12)


def worker_init():
    threadpool_limits(limits=1)
    warnings.simplefilter("error", ConvergenceWarning)


def run():
    checks()
    print(
        sys.version.split()[0],
        np.__version__,
        scipy.__version__,
        sklearn.__version__,
        statsmodels.__version__,
        file=sys.stderr,
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=4, initializer=worker_init) as pool:
        for case in CASES:
            data = list(pool.map(experiment, [(case, i) for i in range(1000, 1200)], chunksize=5))
            by_method = defaultdict(list)
            gaps = []
            for _, _, metrics, checks_ in data:
                for name, row in metrics.items():
                    by_method[name].append(row)
                gaps.extend(checks_)
            print(f"\n### {case}\n")
            print(
                f"Cap hits {100 * np.mean([d[0] for d in data]):.2f}%, zeros "
                f"{100 * np.mean([d[1] for d in data]):.2f}%, "
                f"mean selected {sum(row[5] for row in by_method['AutoPricing'])} times.\n"
            )
            print(
                "| Method | Fits | Mean MAE | Count MAE | Bias | Elasticity MAE | Sign % | "
                "CI n | Cover % | Width | HC0 % | HC0 width |"
            )
            print("| --- |" + " ---: |" * 11)
            for name in NAMES:
                vals = np.asarray(by_method[name])
                if not len(vals):
                    print(f"| {name} | 0 |" + " — |" * 10)
                    continue
                m = np.mean(vals, axis=0)
                sign = "—" if np.isnan(m[4]) else f"{m[4] * 100:.1f}"
                valid = vals[np.isfinite(vals[:, 6])]
                coverage = (
                    f"{valid[:, 6].mean() * 100:.1f} | {valid[:, 7].mean():.3f}"
                    if len(valid)
                    else "— | —"
                )
                hc = f"{100 * m[8]:.1f} | {m[9]:.3f}" if len(m) > 8 else "— | —"
                print(
                    f"| {name} | {len(vals)} | {m[0]:.3f} | {m[1]:.3f} | {m[2]:+.3f} | "
                    f"{m[3]:.3f} | {sign} | {len(valid)} | {coverage} | {hc} |"
                )
            print(
                f"\nLargest absolute slope difference across {len(gaps)} matched "
                f"Poisson comparisons was {max(gaps):.3g}.",
                flush=True,
            )


if __name__ == "__main__":
    run()
