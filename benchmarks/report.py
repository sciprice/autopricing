"""Render the tables of a published benchmark report from its raw JSON result.

Run from the repository root::

    uv run --locked python -m benchmarks.report docs/reports/2026-12-synthetic-benchmark.json

Paste the output between the ``results`` markers of the report. A test compares the
two, so a published number cannot differ from the raw result.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from statistics import median

COMMIT_URL = "https://github.com/sciprice/autopricing/commit"
COMPARISON_LABELS = {
    "test_mae": "Test error",
    "response_mae": "Price-response error",
    "grid_regret": "Contribution lost",
}


def _spread(stats: dict, *, percent: bool) -> str:
    if not stats["n"]:
        return "Undefined"

    def show(value: float) -> str:
        return f"{100 * value:.1f}%" if percent else f"{value:.2f}"

    return f"{show(stats['median'])} ({show(stats['q1'])} to {show(stats['q3'])})"


def _table(header: list[str], rows: list[list[str]]) -> list[str]:
    lines = [header, ["---"] * len(header), *rows]
    return [f"| {' | '.join(line)} |" for line in lines] + [""]


def _provenance(result: dict) -> list[str]:
    env, config = result["environment"], result["configuration"]
    commit = env["git_commit"]
    changes = "with local changes" if env["git_dirty"] else "no local changes"
    seeds = config["seeds"]
    return _table(
        ["Item", "Value"],
        [
            ["AutoPricing", env["autopricing_version"]],
            ["Benchmark code", f"[{commit[:7]}]({COMMIT_URL}/{commit}), {changes}"],
            ["Data", f"Synthetic, {config['generator_version']}"],
            ["Seeds", f"{seeds[0]} to {seeds[-1]} ({len(seeds)} runs per scenario)"],
            ["Price grid", f"{config['price_grid_size']} prices"],
            ["Python", f"{env['python_implementation']} {env['python_version']}"],
            ["Platform", env["platform"]],
            ["Run at", result["created_at"]],
        ],
    )


def _counts(comparison: dict) -> str:
    words = (
        ("better", "autopricing_lower"),
        ("worse", "baseline_lower"),
        ("tied", "tied"),
        ("not comparable", "unpaired"),
    )
    return ", ".join(f"{word} in {comparison[key]}" for word, key in words if comparison[key])


def _scenario(scenario: dict) -> list[str]:
    summary = scenario["summary"]
    selected = ", ".join(f"{name} in {n}" for name, n in summary["selected_model"].items())
    lines = [f"### {scenario['id']}", "", scenario["description"], ""]
    lines += [f"AutoPricing selected: {selected} of {summary['runs']} runs.", ""]
    lines += _table(
        ["Method", "Test error, units", "Price-response error", "Contribution lost"],
        [
            [
                f"`{name}`",
                _spread(method["metrics"]["test_mae"], percent=False),
                _spread(method["metrics"]["response_relative_error"], percent=True),
                _spread(method["metrics"]["grid_relative_regret"], percent=True),
            ]
            for name, method in summary["methods"].items()
        ],
    )
    baselines = list(dict.fromkeys(c["baseline"] for c in summary["comparisons"]))
    counts = {(c["metric"], c["baseline"]): _counts(c) for c in summary["comparisons"]}
    lines += _table(
        ["Measure", *(f"Against `{name}`" for name in baselines)],
        [
            [label, *(counts[metric, name] for name in baselines)]
            for metric, label in COMPARISON_LABELS.items()
        ],
    )
    return lines


def _by_selected_model(result: dict) -> list[str]:
    rows = []
    for scenario in result["scenarios"]:
        for name in scenario["summary"]["selected_model"]:
            runs = [r for r in scenario["runs"] if r.get("selected_model") == name]
            lost = median(r["metrics"]["grid_relative_regret"] for r in runs)
            rows.append([f"`{scenario['id']}`", name, str(len(runs)), f"{100 * lost:.1f}%"])
    return _table(["Scenario", "Selected model", "Runs", "Median contribution lost"], rows)


def render(result: dict) -> str:
    """Markdown for the generated part of a report."""
    lines = ["## Provenance", "", *_provenance(result), "## Results by scenario", ""]
    for scenario in result["scenarios"]:
        lines += _scenario(scenario)
    lines += ["### When AutoPricing selects the mean", "", *_by_selected_model(result)]
    return "\n".join(lines).rstrip("\n") + "\n"


if __name__ == "__main__":
    sys.stdout.write(render(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))))
