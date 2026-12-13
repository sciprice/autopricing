"""Command-line runner for the SciPrice synthetic demand benchmark.

Run from the repository root::

    uv run --locked python -m benchmarks.run --output benchmark-results/synthetic.json
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import subprocess
import sys
from datetime import UTC, datetime
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from benchmarks.evaluate import DEFAULT_GRID_SIZE, METRICS, evaluate_scenario
from benchmarks.synthetic import GENERATOR_VERSION, SCENARIOS, scenario_by_id

SCHEMA_VERSION = "1"
SUITE = "sciprice-synthetic-demand"
REPOSITORY_ROOT = Path(__file__).resolve().parent.parent


def _git(*args: str) -> str | None:
    try:
        completed = subprocess.run(
            ["git", *args], cwd=REPOSITORY_ROOT, capture_output=True, text=True, check=True
        )
    except (OSError, subprocess.CalledProcessError):
        return None
    return completed.stdout.strip()


def environment() -> dict:
    """Execution environment needed to reproduce or audit a result."""
    try:
        autopricing_version = version("autopricing")
    except PackageNotFoundError:
        autopricing_version = None
    status = _git("status", "--porcelain")
    return {
        "git_commit": _git("rev-parse", "HEAD"),
        "git_dirty": None if status is None else bool(status),
        "autopricing_version": autopricing_version,
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
    }


def run(scenario_ids: list[str] | None, seeds: list[int], grid_size: int) -> dict:
    """Evaluate the selected scenarios and return a schema-conforming result."""
    scenarios = SCENARIOS if not scenario_ids else [scenario_by_id(i) for i in scenario_ids]
    return {
        "schema_version": SCHEMA_VERSION,
        "suite": SUITE,
        "kind": "scientific",
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "environment": environment(),
        "configuration": {
            "generator_version": GENERATOR_VERSION,
            "seeds": seeds,
            "price_grid_size": grid_size,
            "scenarios": [scenario.id for scenario in scenarios],
        },
        "scenarios": [evaluate_scenario(s, seeds, grid_size) for s in scenarios],
    }


def write_csv(result: dict, path: Path) -> None:
    """Write one row per scenario and seed."""
    columns = [
        "scenario",
        "category",
        "seed",
        "dataset_sha256",
        "status",
        "selected_model",
        "test_mae_verified",
        *METRICS,
    ]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        for scenario in result["scenarios"]:
            for run_record in scenario["runs"]:
                writer.writerow(
                    {
                        "scenario": scenario["id"],
                        "category": scenario["category"],
                        **run_record,
                        **run_record.get("metrics", {}),
                    }
                )


def format_summary(result: dict) -> str:
    """Human-readable medians with interquartile ranges."""

    def cell(stats: dict) -> str:
        if not stats["n"]:
            return "undefined"
        return f"{stats['median']:.3f} [{stats['q1']:.3f}, {stats['q3']:.3f}]"

    shown = ("test_mae", "oracle_mae", "mean_benchmark_mae", "response_mae", "grid_relative_regret")
    lines = [
        f"{SUITE} · {len(result['configuration']['seeds'])} seeds · "
        f"commit {result['environment']['git_commit'] or 'unknown'}",
        "Median [first quartile, third quartile] across seeds. Synthetic data.",
    ]
    for scenario in result["scenarios"]:
        summary = scenario["summary"]
        lines.append("")
        lines.append(f"{scenario['id']} ({scenario['category']})")
        lines.append(f"  status: {summary['status']}  selected: {summary['selected_model']}")
        for name in shown:
            lines.append(f"  {name:<22} {cell(summary['metrics'][name])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--seeds", type=int, default=20, help="evaluate seeds 0..N-1")
    parser.add_argument("--scenario", action="append", help="scenario id; repeatable")
    parser.add_argument("--grid-size", type=int, default=DEFAULT_GRID_SIZE)
    parser.add_argument("--output", type=Path, help="write the full JSON result here")
    parser.add_argument("--csv", type=Path, help="write one CSV row per run here")
    parser.add_argument("--list", action="store_true", help="list scenarios and exit")
    args = parser.parse_args(argv)

    if args.list:
        for scenario in SCENARIOS:
            print(f"{scenario.id:<32} {scenario.category:<11} {scenario.description}")
        return 0
    if args.seeds < 1:
        parser.error("--seeds must be at least 1")
    try:
        result = run(args.scenario, list(range(args.seeds)), args.grid_size)
    except KeyError as error:
        parser.error(str(error.args[0]))

    for path, writer in ((args.output, None), (args.csv, write_csv)):
        if path is None:
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        if writer is None:
            text = json.dumps(result, indent=2, allow_nan=False)
            path.write_text(text + "\n", encoding="utf-8")
        else:
            writer(result, path)
    print(format_summary(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
