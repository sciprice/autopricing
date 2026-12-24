"""Deterministic profiles of AutoPricing's performance workloads.

Run from the repository root::

    uv run --locked python -m benchmarks.profiling
    uv run --locked python -m benchmarks.profiling --workload fit_demand/100000 --top 15

cProfile adds overhead to every Python call, which inflates code that makes many
small calls. Use profiles to see where time goes and pyperf results to measure how
much. Setup runs before profiling, and one untimed call warms caches.
"""

from __future__ import annotations

import argparse
import cProfile
import io
import os
import pstats
import sys
from pathlib import Path

from benchmarks.workloads import Workload, workloads

DEFAULT_WORKLOADS = (
    "fit_demand/112",
    "fit_demand/100000",
    "scenarios/21",
    "scenarios/100000",
    "observations/100000",
    "portfolio/1000",
)


def profile(workload: Workload, repeat: int) -> pstats.Stats:
    """Profile ``repeat`` calls of a workload after setup and one warmup call."""
    argument = workload.setup()
    workload.call(argument)
    profiler = cProfile.Profile()
    profiler.enable()
    for _ in range(repeat):
        workload.call(argument)
    profiler.disable()
    return pstats.Stats(profiler)


def _repeat_for(workload: Workload) -> int:
    # Roughly constant work per profile: many repetitions for small inputs.
    return max(1, 200_000 // workload.size) if workload.size < 1_000 else 5


def report(stats: pstats.Stats, top: int) -> str:
    """Functions with the most time in their own body, with project-relative paths."""
    stream = io.StringIO()
    stats.stream = stream
    stats.sort_stats("tottime", "cumulative").print_stats(top)
    root = str(Path(__file__).resolve().parent.parent) + os.sep
    # Windows paths use backslashes. Print the same relative paths everywhere.
    lines = [line.replace(root, "").replace("\\", "/") for line in stream.getvalue().splitlines()]
    return "\n".join(line for line in lines if line.strip())


def main(argv: list[str] | None = None) -> int:
    available = {workload.name: workload for workload in workloads()}
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--workload", action="append", help="workload name; repeatable")
    parser.add_argument("--top", type=int, default=10, help="functions to show")
    parser.add_argument("--output", type=Path, help="directory for .pstats files")
    args = parser.parse_args(argv)

    names = args.workload or list(DEFAULT_WORKLOADS)
    unknown = sorted(set(names) - set(available))
    if unknown:
        parser.error(f"unknown workload: {', '.join(unknown)}")
    for name in names:
        workload = available[name]
        repeat = _repeat_for(workload)
        stats = profile(workload, repeat)
        print(f"== {name} · {repeat} calls")
        print(report(stats, args.top))
        if args.output:
            args.output.mkdir(parents=True, exist_ok=True)
            stats.dump_stats(args.output / f"{name.replace('/', '-')}.pstats")
    return 0


if __name__ == "__main__":
    sys.exit(main())
