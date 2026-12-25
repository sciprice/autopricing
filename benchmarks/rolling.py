"""Compare ways to choose between AutoPricing's models over one or several origins.

Run from the repository root::

    uv run --locked python -m benchmarks.rolling --output benchmark-results/rolling.json

The protocol is in docs/reports/2026-12-selection-stability.md. Every candidate score
comes from ``fit_demand`` itself. Rules see only the history, never the test block.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from math import isclose, sqrt
from pathlib import Path
from statistics import fmean, linear_regression, median, stdev

from autopricing import Observation
from benchmarks.evaluate import DEFAULT_GRID_SIZE, HarnessError, _score_method, _scoring
from benchmarks.methods import AUTOPRICING
from benchmarks.report import _provenance, _table
from benchmarks.run import environment
from benchmarks.synthetic import (
    GENERATOR_VERSION,
    SCENARIOS,
    LinearDemand,
    RandomizedPrices,
    Scenario,
)

SUITE = "sciprice-selection-stability"
FOLD_SIZE = 14
ORIGINS = (42, 56, 70, 84)  # Training days before each validation block.
RULES = ("single-14", "single-56", "rolling-4x14")
REFERENCE = RULES[0]
METRICS = ("test_mae", "response_relative_error", "grid_relative_regret")
FIRST_SEED, SEED_COUNT = 100, 500

# Same average volume, prices and shock as linear-randomized, without a price effect.
NO_PRICE_RESPONSE = Scenario(
    id="no-price-response",
    category="robustness",
    description="Demand does not depend on price. Prices are randomized.",
    expectation="The mean is the correct model, so choosing the linear model is a mistake.",
    demand=LinearDemand(intercept=20.0, slope=0.0),
    prices=RandomizedPrices(low=8.0, high=12.0),
    shock_scale=6.0,
    unit_cost=2.0,
)
STUDY_SCENARIOS = (*SCENARIOS, NO_PRICE_RESPONSE)

Scores = dict[str, float]


@dataclass(frozen=True, slots=True)
class FixedFit:
    """One named model fitted on the whole history, without selection."""

    intercept: float
    slope: float
    low: float
    high: float

    def predict(self, prices: tuple[float, ...]) -> tuple[float | None, ...]:
        return tuple(
            max(0.0, self.intercept + self.slope * price)
            if self.low <= price <= self.high
            else None
            for price in prices
        )

    def details(self) -> dict:
        return {}


def fit_fixed(name: str, history: tuple[Observation, ...]) -> FixedFit:
    prices, units = [row.price for row in history], [float(row.units) for row in history]
    slope, intercept = linear_regression(prices, units) if name == "linear" else (0.0, fmean(units))
    return FixedFit(intercept, slope, min(prices), max(prices))


def validation_scores(history: tuple[Observation, ...], validation_size: int):
    """Model errors on the trailing block, and the fit, from AutoPricing itself."""
    fitted = AUTOPRICING.fit(history, validation_size=validation_size)
    return dict(fitted.study.validation_mae), fitted


def choose(scores: list[Scores]) -> str:
    """Lowest average error among models scored at every origin. The mean wins ties."""
    if not all("linear" in score for score in scores):
        return "mean"
    linear, mean = (fmean(score[name] for score in scores) for name in ("linear", "mean"))
    return "linear" if linear < mean else "mean"


def select(history: tuple[Observation, ...]) -> dict:
    """Each rule's choice, and the choice at each origin, from the history alone."""
    if len(history) != ORIGINS[-1] + FOLD_SIZE:
        raise HarnessError("the protocol needs 98 history periods")
    folds = [validation_scores(history[: o + FOLD_SIZE], FOLD_SIZE)[0] for o in ORIGINS]
    last, single = validation_scores(history, FOLD_SIZE)
    long, longer = validation_scores(history, len(history) - ORIGINS[0])
    choices = dict(zip(RULES, (choose([last]), choose([long]), choose(folds)), strict=True))
    for rule, fitted in (("single-14", single), ("single-56", longer)):
        if fitted.study.model_name != choices[rule]:
            raise HarnessError("AutoPricing and the harness disagree on the selected model")
        prices = tuple(row.price for row in history)
        ours = fit_fixed(choices[rule], history).predict(prices)
        if not all(map(_close, ours, fitted.predict(prices))):
            raise HarnessError("AutoPricing and the harness disagree on the refitted model")
    return {"origins": [choose([fold]) for fold in folds], "rules": choices}


def _close(a: float, b: float) -> bool:
    return isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def evaluate_run(scenario: Scenario, seed: int) -> dict:
    series = scenario.generate(seed)
    history = series.observations[: -scenario.test_size]
    test = series.observations[-scenario.test_size :]
    scoring = _scoring(scenario, history, test, DEFAULT_GRID_SIZE)
    models = {}
    for name in ("mean", "linear"):
        metrics = _score_method(name, fit_fixed(name, history), **scoring)["metrics"]
        models[name] = {metric: metrics[metric] for metric in METRICS}
    return {
        "seed": seed,
        "dataset_sha256": series.sha256(),
        **select(history),
        "models": models,
    }


def run(
    seeds: list[int],
    scenarios: tuple = STUDY_SCENARIOS,
    suite: str = SUITE,
    generator_version: str = GENERATOR_VERSION,
) -> dict:
    return {
        "suite": suite,
        "kind": "scientific",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "environment": environment(),
        "configuration": {
            "generator_version": generator_version,
            "seeds": seeds,
            "price_grid_size": DEFAULT_GRID_SIZE,
            "origins": list(ORIGINS),
            "fold_size": FOLD_SIZE,
            "rules": list(RULES),
        },
        "scenarios": [
            {
                "id": scenario.id,
                "description": scenario.description,
                "data_generating_process": scenario.describe(),
                "runs": [evaluate_run(scenario, seed) for seed in seeds],
            }
            for scenario in scenarios
        ],
    }


# --- Report ---------------------------------------------------------------------


def outcome(record: dict, rule: str, metric: str) -> float | None:
    return record["models"][record["rules"][rule]][metric]


def paired(runs: list[dict], rule: str, reference: str, metric: str) -> tuple[float, float, float]:
    """Mean paired difference (rule minus reference) with a 95% normal interval."""
    pairs = [(outcome(r, rule, metric), outcome(r, reference, metric)) for r in runs]
    return mean_interval([a - b for a, b in pairs if a is not None and b is not None])


def mean_interval(differences: list[float]) -> tuple[float, float, float]:
    """Mean with a 95% normal interval."""
    center = fmean(differences)
    half = 1.96 * stdev(differences) / sqrt(len(differences))
    return center, center - half, center + half


def _points(interval: tuple[float, float, float]) -> str:
    center, low, high = (100 * value + 0.0 for value in interval)
    return f"{center:+.2f} ({low:+.2f} to {high:+.2f})"


def _average(runs: list[dict], metric: str, scale: float = 1.0) -> Callable[[str], str]:
    def cell(rule: str) -> str:
        values = [v for r in runs if (v := outcome(r, rule, metric)) is not None]
        return f"{scale * fmean(values):.2f}" + ("%" if scale == 100 else "")

    return cell


def render(result: dict) -> str:
    """Markdown for the generated part of the report."""
    scenarios = {scenario["id"]: scenario["runs"] for scenario in result["scenarios"]}
    names = [f"`{rule}`" for rule in RULES]

    def by_rule(cell: Callable[[list[dict]], Callable[[str], str]]) -> list[str]:
        rows = [[f"`{i}`", *map(cell(runs), RULES)] for i, runs in scenarios.items()]
        return _table(["Scenario", *names], rows)

    def share(count: int, runs: list[dict]) -> str:
        return f"{100 * count / len(runs):.0f}%"

    stability = []
    for i, runs in scenarios.items():
        votes = Counter(r["origins"].count("linear") for r in runs)
        n = len(ORIGINS)
        by_origin = [share(sum(r["origins"][k] == "linear" for r in runs), runs) for k in range(n)]
        cells = (votes[n], sum(votes[k] for k in range(1, n)), votes[0])
        stability.append([f"`{i}`", *(share(c, runs) for c in cells), ", ".join(by_origin)])

    comparisons = (
        ("single-56", REFERENCE),
        ("rolling-4x14", REFERENCE),
        ("rolling-4x14", "single-56"),
    )
    differences = [
        [f"`{i}`", *(_points(paired(runs, a, b, METRICS[2])) for a, b in comparisons)]
        for i, runs in scenarios.items()
    ]
    return (
        "\n".join(
            [
                "## Provenance",
                "",
                *_provenance(result),
                "## Results",
                "",
                "### Do the four origins agree?",
                "",
                *_table(
                    [
                        "Scenario",
                        "All chose linear",
                        "Split",
                        "All chose the mean",
                        "Linear, by origin",
                    ],
                    stability,
                ),
                "### How often each rule chose the mean",
                "",
                *by_rule(
                    lambda runs: (
                        lambda rule: share(sum(r["rules"][rule] == "mean" for r in runs), runs)
                    )
                ),
                "### Average contribution lost",
                "",
                *by_rule(lambda runs: _average(runs, METRICS[2], 100)),
                "Differences in percentage points, paired by seed, with 95% intervals.",
                "Negative means the first rule lost less.",
                "",
                *_table(["Scenario", *(f"`{a}` minus `{b}`" for a, b in comparisons)], differences),
                "### Average price-response error",
                "",
                *by_rule(lambda runs: _average(runs, METRICS[1], 100)),
                "### Average test error, units per day",
                "",
                *by_rule(lambda runs: _average(runs, METRICS[0])),
                "### Contribution lost by each model, whichever was chosen",
                "",
                *_table(
                    [
                        "Scenario",
                        "Mean model, average",
                        "Linear model, average",
                        "Linear model, median",
                    ],
                    [
                        [f"`{i}`"]
                        + [
                            f"{100 * f(r['models'][m][METRICS[2]] for r in runs):.2f}%"
                            for f, m in ((fmean, "mean"), (fmean, "linear"), (median, "linear"))
                        ]
                        for i, runs in scenarios.items()
                    ],
                ),
            ]
        ).rstrip("\n")
        + "\n"
    )


def main(
    argv: list[str] | None = None,
    *,
    description: str = __doc__.splitlines()[0],
    first_seed: int = FIRST_SEED,
    run_study: Callable[[list[int]], dict] = run,
    render_study: Callable[[dict], str] | None = None,
) -> int:
    render_study = render_study or render
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--first-seed", type=int, default=first_seed)
    parser.add_argument("--seeds", type=int, default=SEED_COUNT, help="number of seeds")
    parser.add_argument("--output", type=Path, help="write the raw JSON result here")
    parser.add_argument("--render", type=Path, help="print the tables of a saved result and exit")
    args = parser.parse_args(argv)
    if args.render:
        sys.stdout.write(render_study(json.loads(args.render.read_text(encoding="utf-8"))))
        return 0
    if args.seeds < 2 or args.first_seed < 0:
        parser.error("--seeds must be at least 2 and --first-seed nonnegative")
    result = run_study(list(range(args.first_seed, args.first_seed + args.seeds)))
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, allow_nan=False) + "\n", encoding="utf-8")
    sys.stdout.write(render_study(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
