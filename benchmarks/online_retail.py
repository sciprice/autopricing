"""Compare predictions of daily units on real sales, from UCI Online Retail II.

Run from the repository root::

    uv run --locked python -m benchmarks.datasets.acquire uci-online-retail-ii
    uv run --locked python -m benchmarks.online_retail --output benchmark-results/retail.json

The protocol is in docs/reports/2026-12-online-retail.md. The data are observational, so
the results show predictive accuracy and not the effect of changing a price.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections import defaultdict
from collections.abc import Callable
from datetime import UTC, date, datetime
from math import isclose, sqrt
from pathlib import Path
from statistics import fmean, median

from autopricing import Observation, fit_demand
from benchmarks.datasets.acquire import DATA_DIRECTORY, AcquisitionError, entry
from benchmarks.datasets.online_retail import (
    DATASET_ID,
    ProductDay,
    blocks,
    observations,
    product_days,
    read_archive,
)
from benchmarks.evaluate import HarnessError
from benchmarks.methods import AUTOPRICING, LogLogOLS, MethodRejected, PoissonPML
from benchmarks.report import COMMIT_URL, _table
from benchmarks.run import environment

SUITE = "sciprice-online-retail"
SERIES_DAYS = 112
TEST_DAYS = 14
HISTORY_DAYS = SERIES_DAYS - TEST_DAYS
REFERENCE = "mean"
VALIDATION_DAYS = {"autopricing-56": 56, "autopricing-14": 14}
METHODS = ("mean", "median", "autopricing-56", "autopricing-14", "log-log-ols", "ppml")
# The first is the main definition of a day's price and the second the sensitivity check.
PRICES = ("median_price", "average_price")

Rows = tuple[Observation, ...]
Predictor = Callable[[tuple[float, ...]], tuple[float | None, ...]]


def evaluate_series(rows: Rows) -> dict:
    """Fit every method on the history and score all of them on the same test days."""
    history, test = rows[:HISTORY_DAYS], rows[HISTORY_DAYS:]
    low, high = min(r.price for r in history), max(r.price for r in history)
    covered = [row for row in test if low <= row.price <= high]
    scale = fmean(row.units for row in history)
    predictors, selected = _fit(history)
    _check_public_api(rows, predictors, selected)

    errors: dict[str, float | None] = {}
    for name in METHODS:
        predict = predictors.get(name)
        if predict is None or not covered:
            errors[name] = None
            continue
        units = predict(tuple(row.price for row in covered))
        if None in units:
            raise HarnessError(f"{name} did not predict inside the history price range")
        errors[name] = fmean(abs(u - r.units) for u, r in zip(units, covered, strict=True)) / scale
    return {
        "first_test_day": test[0].period.isoformat(),
        "history_prices": len({row.price for row in history}),
        "test_days_scored": len(covered),
        "average_units": scale,
        "selected": selected,
        "scaled_error": errors,
    }


def _fit(history: Rows) -> tuple[dict[str, Predictor], dict[str, str]]:
    """Predictors by method. A method that declines to fit is left out."""

    def constant(value: float) -> Predictor:
        return lambda prices: (value,) * len(prices)

    units = [row.units for row in history]
    predictors = {"mean": constant(fmean(units)), "median": constant(float(median(units)))}
    selected = {}
    for name, days in VALIDATION_DAYS.items():
        fitted = AUTOPRICING.fit(history, validation_size=days)
        predictors[name] = fitted.predict
        selected[name] = fitted.study.model_name
    for method in (LogLogOLS(), PoissonPML()):
        try:
            predictors[method.info.name] = method.fit(history, validation_size=0).predict
        except MethodRejected:
            continue
    return predictors, selected


def _check_public_api(rows: Rows, predictors: dict[str, Predictor], selected: dict) -> None:
    """A user calling fit_demand on the whole series must get the same model."""
    for name, days in VALIDATION_DAYS.items():
        study = fit_demand(rows, validation_size=days, test_size=TEST_DAYS)
        prices = (study.min_fitted_price, study.max_fitted_price)
        theirs = study.scenario_batch(prices, unit_cost=0.0).projected_units
        same = all(map(isclose, theirs, predictors[name](prices)))
        if study.model_name != selected[name] or not same:
            raise HarnessError("AutoPricing's fit depends on the test days")


def evaluate(days: dict[str, list[ProductDay]], price: str) -> list[dict]:
    return [
        {"product": code, "block": index, **evaluate_series(observations(block, price))}
        for code, product in days.items()
        for index, block in enumerate(blocks(product, SERIES_DAYS))
    ]


def fingerprint(days: dict[str, list[ProductDay]]) -> str:
    """Hash of the cleaned daily table, to show that two runs used the same series."""
    digest = hashlib.sha256()
    for code, product in days.items():
        for d in product:
            line = f"{code},{d.day},{d.units},{d.median_price!r},{d.average_price!r}\n"
            digest.update(line.encode())
    return digest.hexdigest()


def run(archive: Path) -> dict:
    item = entry(DATASET_ID)
    days, counts = product_days(read_archive(archive))
    return {
        "suite": SUITE,
        "kind": "scientific",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "environment": environment(),
        "dataset": {
            "id": DATASET_ID,
            "license": item["terms"]["license"],
            "attribution": item["terms"]["attribution"],
            "archive_sha256": item["files"][0]["sha256"],
            "daily_table_sha256": fingerprint(days),
            "counts": counts,
        },
        "configuration": {
            "series_days": SERIES_DAYS,
            "test_days": TEST_DAYS,
            "validation_days": VALIDATION_DAYS,
            "methods": list(METHODS),
        },
        "series": {price: evaluate(days, price) for price in PRICES},
    }


# --- Report ---------------------------------------------------------------------


def differences(series: list[dict], method: str, reference: str) -> list[tuple[str, float]]:
    """Product and paired difference in scaled error, where both methods have one."""
    pairs = [
        (s["product"], s["scaled_error"][method], s["scaled_error"][reference]) for s in series
    ]
    return [(product, a - b) for product, a, b in pairs if a is not None and b is not None]


def clustered_interval(values: list[tuple[str, float]]) -> tuple[float, float, float]:
    """Mean with a 95% normal interval that allows for dependence within a product."""
    center = fmean(value for _, value in values)
    totals: dict[str, float] = defaultdict(float)
    for product, value in values:
        totals[product] += value - center
    groups = len(totals)
    if groups < 2:
        raise ValueError("an interval needs at least two products")
    variance = sum(total**2 for total in totals.values()) * groups / (groups - 1)
    half = 1.96 * sqrt(variance) / len(values)
    return center, center - half, center + half


def verdict(interval: tuple[float, float, float]) -> str:
    _, low, high = interval
    return "helps" if high < 0 else "hurts" if low > 0 else "no clear difference"


def quarter(day: str) -> str:
    parsed = date.fromisoformat(day)
    return f"{parsed.year} Q{(parsed.month + 2) // 3}"


def _interval(interval: tuple[float, float, float]) -> str:
    center, low, high = (100 * value + 0.0 for value in interval)
    return f"{center:+.1f} ({low:+.1f} to {high:+.1f})"


def _share(count: int, total: int) -> str:
    return f"{100 * count / total:.0f}%"


def _methods_table(series: list[dict]) -> list[str]:
    """Two tables, because one with every column is too wide for a phone."""
    levels, comparisons = [], []
    for name in METHODS:
        errors = [e for s in series if (e := s["scaled_error"][name]) is not None]
        average, middle = (f"{100 * f(errors):.1f}%" for f in (fmean, median))
        levels.append([f"`{name}`", str(len(errors)), average, middle])
        if name == REFERENCE:
            continue
        paired = differences(series, name, REFERENCE)
        better = sum(value < 0 for _, value in paired)
        worse = sum(value > 0 for _, value in paired)
        shares = [_share(count, len(paired)) for count in (better, worse)]
        comparisons.append([f"`{name}`", _interval(clustered_interval(paired)), *shares])
    return [
        *_table(["Method", "Series", "Average", "Median"], levels),
        *_table(["Method", f"Minus `{REFERENCE}`", "Better", "Worse"], comparisons),
    ]


def _quarters_table(series: list[dict]) -> list[str]:
    grouped = defaultdict(list)
    for s in series:
        grouped[quarter(s["first_test_day"])].append(s)
    rows = []
    for name, members in sorted(grouped.items()):
        row = [name, str(len(members))]
        for reference in (REFERENCE, "autopricing-14"):
            values = differences(members, "autopricing-56", reference)
            enough = len({product for product, _ in values}) > 1
            row.append(_interval(clustered_interval(values)) if enough else "Too few")
        rows.append(row)
    return _table(["Test days start", "Series", "Minus `mean`", "Minus `autopricing-14`"], rows)


def _questions_table(series: list[dict]) -> list[str]:
    rows = []
    for question, reference in (
        ("Does price help?", REFERENCE),
        ("Does the longer validation block help?", "autopricing-14"),
    ):
        interval = clustered_interval(differences(series, "autopricing-56", reference))
        rows.append([question, f"`{reference}`", _interval(interval), verdict(interval)])
    return _table(["Question", "`autopricing-56` minus", "Points", "Verdict"], rows)


def _description(series: list[dict]) -> list[str]:
    scored = sum(s["test_days_scored"] for s in series)
    total = len(series) * TEST_DAYS
    rows = [
        ["Series", f"{len(series):,} from {len({s['product'] for s in series}):,} products"],
        ["Test days scored", f"{scored:,} of {total:,} ({_share(scored, total)})"],
        ["Series without a scored day", str(sum(not s["test_days_scored"] for s in series))],
        [
            "Series with one price in the history",
            str(sum(s["history_prices"] == 1 for s in series)),
        ],
    ]
    for name in VALIDATION_DAYS:
        linear = sum(s["selected"][name] == "linear" for s in series)
        rows.append([f"`{name}` chose the linear model", _share(linear, len(series))])
    return _table(["Item", "Value"], rows)


def render(result: dict) -> str:
    """Markdown for the generated part of the report."""
    env, dataset = result["environment"], result["dataset"]
    commit, counts = env["git_commit"], dataset["counts"]
    changes = "with local changes" if env["git_dirty"] else "no local changes"
    provenance = [
        ["AutoPricing", env["autopricing_version"]],
        ["Benchmark code", f"[{commit[:7]}]({COMMIT_URL}/{commit}), {changes}"],
        ["Data", f"UCI Online Retail II, archive SHA-256 `{dataset['archive_sha256'][:12]}…`"],
        ["Python", f"{env['python_implementation']} {env['python_version']}"],
        ["Platform", env["platform"]],
        ["Run at", result["created_at"]],
    ]
    steps = (
        ("Rows in both sheets", "rows"),
        ("Repeated on the second sheet", "repeated_rows"),
        ("Cancellations", "cancellation_rows"),
        ("Price or quantity of zero or less", "nonpositive_rows"),
        ("Not a product", "other_code_rows"),
        ("Orders cancelled the same day", "cancelled_same_day_rows"),
        ("Order lines used", "used_rows"),
        ("Product-days", "product_days"),
        ("Products", "products"),
    )
    main, sensitivity = (result["series"][price] for price in PRICES)
    lines = [
        *("## Provenance", "", *_table(["Item", "Value"], provenance)),
        *("## Results", "", "### From orders to daily series", ""),
        *_table(["Step", "Count"], [[label, f"{counts[key]:,}"] for label, key in steps]),
        *_description(main),
        *("### The two questions", ""),
        "Differences in scaled error, in percentage points. Negative means `autopricing-56` was",
        "more accurate. The 95% intervals are in parentheses.",
        *("", *_questions_table(main)),
        *("### Scaled error of each method", ""),
        "*Better* and *Worse* are the shares of series in which a method beat or lost to `mean`.",
        *("", *_methods_table(main)),
        *("### By quarter", "", *_quarters_table(main)),
        *("### Sensitivity: the average price paid as the price of the day", ""),
        *(*_description(sensitivity), *_questions_table(sensitivity)),
        *_methods_table(sensitivity),
    ]
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    default = DATA_DIRECTORY / entry(DATASET_ID)["files"][0]["name"]
    parser.add_argument("--archive", type=Path, default=default, help="the downloaded archive")
    parser.add_argument("--output", type=Path, help="write the raw JSON result here")
    parser.add_argument("--render", type=Path, help="print the tables of a saved result and exit")
    args = parser.parse_args(argv)
    if args.render:
        sys.stdout.write(render(json.loads(args.render.read_text(encoding="utf-8"))))
        return 0
    try:
        result = run(args.archive)
    except (AcquisitionError, OSError) as error:
        parser.exit(1, f"{error}\n")
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, allow_nan=False) + "\n", encoding="utf-8")
    sys.stdout.write(render(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
