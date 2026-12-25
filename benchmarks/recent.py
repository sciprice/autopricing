"""Compare giving AutoPricing the whole history or only its most recent days.

Run from the repository root::

    uv run --locked python -m benchmarks.recent --output benchmark-results/recent.json

The protocol is in docs/reports/2026-12-recent-days.md. Every fit and projection comes
from AutoPricing's public API. The data comes from ``benchmarks.drift``.
"""

from __future__ import annotations

import sys
from datetime import UTC, datetime
from statistics import fmean

from benchmarks import rolling
from benchmarks.drift import GENERATOR_VERSION, SCENARIOS, DriftScenario
from benchmarks.evaluate import DEFAULT_GRID_SIZE, HarnessError, price_grid
from benchmarks.methods import AUTOPRICING
from benchmarks.report import _provenance, _table
from benchmarks.run import environment

SUITE = "sciprice-recent-days"
FIRST_SEED = 1100
# Days given to AutoPricing, and how many of them it validates on.
RULES = {"all-98": (98, 56), "recent-56": (56, 28), "recent-28": (28, 14)}
REFERENCE = "all-98"
STEADY = ("steady", "sparse-steady")


def evaluate_run(scenario: DriftScenario, seed: int) -> dict:
    series = scenario.generate(seed)
    history = series.observations[: -scenario.test_size]
    test = series.observations[-scenario.test_size :]
    fits = {
        rule: AUTOPRICING.fit(history[-days:], validation_size=validation)
        for rule, (days, validation) in RULES.items()
    }

    def contribution(price: float) -> float:
        return (price - scenario.unit_cost) * scenario.expected_units(price)

    grids = {
        rule: price_grid(fit.study.min_fitted_price, fit.study.max_fitted_price, DEFAULT_GRID_SIZE)
        for rule, fit in fits.items()
    }
    best = max(contribution(price) for grid in grids.values() for price in grid)
    # The ranges are nested, so the shortest history sets the prices that all rules cover.
    shared = grids[min(RULES, key=lambda rule: RULES[rule][0])]
    truth = [scenario.expected_units(price) for price in shared]
    covered = [row for row in test if shared[0] <= row.price <= shared[-1]]

    rules = {}
    for rule, fit in fits.items():
        scenarios = fit.study.scenarios(grids[rule], unit_cost=scenario.unit_cost)
        # max keeps the first of equal values, so ties go to the lowest price.
        chosen = max(scenarios, key=lambda s: s.projected_contribution).price
        on_shared = fit.predict(tuple(shared))
        on_test = fit.predict(tuple(row.price for row in covered))
        if None in on_shared or None in on_test:
            raise HarnessError(f"{rule} does not cover the shared price range")
        rules[rule] = {
            "selected_model": fit.study.model_name,
            "chosen_price": chosen,
            "contribution_lost": 1 - contribution(chosen) / best,
            "response_error": fmean(map(_gap, on_shared, truth)) / fmean(truth),
            "test_mae": (
                fmean(map(_gap, on_test, (row.units for row in covered))) if covered else None
            ),
        }
    return {"seed": seed, "dataset_sha256": series.sha256(), "rules": rules}


def _gap(a: float, b: float) -> float:
    return abs(a - b)


def run(seeds: list[int]) -> dict:
    return {
        "suite": SUITE,
        "kind": "scientific",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "environment": environment(),
        "configuration": {
            "generator_version": GENERATOR_VERSION,
            "seeds": seeds,
            "price_grid_size": DEFAULT_GRID_SIZE,
            "rules": {
                rule: {"history_days": days, "validation_days": validation}
                for rule, (days, validation) in RULES.items()
            },
        },
        "scenarios": [
            {
                "id": scenario.id,
                "description": scenario.description,
                "data_generating_process": scenario.describe(),
                "runs": [evaluate_run(scenario, seed) for seed in seeds],
            }
            for scenario in SCENARIOS
        ],
    }


# --- Report ---------------------------------------------------------------------


def difference(runs: list[dict], rule: str, metric: str) -> tuple[float, float, float]:
    """Mean of rule minus reference, paired by seed, with a 95% normal interval."""
    pairs = [(r["rules"][rule][metric], r["rules"][REFERENCE][metric]) for r in runs]
    return rolling.mean_interval([a - b for a, b in pairs if a is not None and b is not None])


def verdict(interval: tuple[float, float, float]) -> str:
    _, low, high = interval
    return "helps" if high < 0 else "hurts" if low > 0 else "unclear"


def render(result: dict) -> str:
    """Markdown for the generated part of the report."""
    scenarios = {scenario["id"]: scenario["runs"] for scenario in result["scenarios"]}
    shorter = [rule for rule in RULES if rule != REFERENCE]

    def averages(metric: str, percent: bool) -> list[str]:
        def cell(runs: list[dict], rule: str) -> str:
            values = [v for r in runs if (v := r["rules"][rule][metric]) is not None]
            return f"{100 * fmean(values):.2f}%" if percent else f"{fmean(values):.2f}"

        rows = [[f"`{i}`", *(cell(runs, rule) for rule in RULES)] for i, runs in scenarios.items()]
        return _table(["Scenario", *(f"`{rule}`" for rule in RULES)], rows)

    def differences(metric: str) -> list[str]:
        rows = []
        for i, runs in scenarios.items():
            intervals = [difference(runs, rule, metric) for rule in shorter]
            cells = [f"{rolling._points(x)}, {verdict(x)}" for x in intervals]
            rows.append([f"`{i}`", *cells])
        return _table(["Scenario", *(f"`{rule}` minus `{REFERENCE}`" for rule in shorter)], rows)

    def tally(rule: str, metric: str) -> list[str]:
        verdicts = {i: verdict(difference(runs, rule, metric)) for i, runs in scenarios.items()}
        changing = [v for i, v in verdicts.items() if i not in STEADY]
        return [
            f"`{rule}`",
            *(str(changing.count(word)) for word in ("helps", "hurts", "unclear")),
            *(verdicts[i] for i in STEADY),
        ]

    tally_header = ["Rule", "Helps", "Hurts", "Unclear", *(f"`{i}`" for i in STEADY)]
    note = [
        "Differences in percentage points, paired by seed, with 95% intervals. Negative means the",
        "shorter history did better.",
        "",
    ]
    mean_share = [
        [
            f"`{i}`",
            *(
                f"{100 * fmean(r['rules'][rule]['selected_model'] == 'mean' for r in runs):.0f}%"
                for rule in RULES
            ),
        ]
        for i, runs in scenarios.items()
    ]
    lines = [
        *("## Provenance", "", *_provenance(result), "## Results", ""),
        *("### Average contribution lost", "", *averages("contribution_lost", True)),
        *(*note, *differences("contribution_lost")),
        *("Counts over the eight changing scenarios, then the two steady ones:", ""),
        *_table(tally_header, [tally(rule, "contribution_lost") for rule in shorter]),
        *("### Average price-response error", "", *averages("response_error", True)),
        *(*note, *differences("response_error")),
        *_table(tally_header, [tally(rule, "response_error") for rule in shorter]),
        *("### Average test error, units per day", "", *averages("test_mae", False)),
        *("### How often each rule chose the mean", ""),
        *_table(["Scenario", *(f"`{rule}`" for rule in RULES)], mean_share),
    ]
    return "\n".join(lines).rstrip("\n") + "\n"


def main(argv: list[str] | None = None) -> int:
    return rolling.main(
        argv,
        description=__doc__.splitlines()[0],
        first_seed=FIRST_SEED,
        run_study=run,
        render_study=render,
    )


if __name__ == "__main__":
    sys.exit(main())
