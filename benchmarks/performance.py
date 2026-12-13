"""pyperf suite for AutoPricing's computational performance.

Run from the repository root on a quiet machine::

    uv run --locked python -m benchmarks.performance -o benchmark-results/performance.json
    uv run --locked python -m pyperf stats benchmark-results/performance.json

pyperf runs each benchmark in separate worker processes and stores every value
with system metadata. Compare two result files with ``pyperf compare_to``. CI
runs ``--sizes smoke --debug-single-value`` to check that the suite executes;
timings from shared runners are not evidence.
"""

from __future__ import annotations

import platform
import subprocess
from time import perf_counter

import pyperf

from benchmarks.run import environment
from benchmarks.workloads import (
    FULL_CANDIDATES,
    FULL_PERIODS,
    SCENARIO_ID,
    SEED,
    SMOKE_CANDIDATES,
    SMOKE_PERIODS,
    STUDY_PERIODS,
    Workload,
    workloads,
)

SIZES = {
    "full": (FULL_PERIODS, FULL_CANDIDATES),
    "smoke": (SMOKE_PERIODS, SMOKE_CANDIDATES),
}


def _time(loops: int, workload: Workload) -> float:
    argument = workload.setup()
    call = workload.call
    start = perf_counter()
    for _ in range(loops):
        call(argument)
    return perf_counter() - start


def _forward_sizes(command: list[str], args) -> None:
    command.extend(("--sizes", args.sizes))


def _macos_cpu_model() -> dict[str, str]:
    # pyperf reads the CPU model from /proc/cpuinfo, which macOS does not have.
    if platform.system() != "Darwin":
        return {}
    try:
        completed = subprocess.run(
            ["sysctl", "-n", "machdep.cpu.brand_string"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return {}
    model = completed.stdout.strip()
    return {"cpu_model_name": model} if model else {}


def _metadata() -> dict[str, str]:
    env = environment()
    return {
        **_macos_cpu_model(),
        "autopricing_version": str(env["autopricing_version"]),
        "git_commit": str(env["git_commit"]),
        "git_dirty": str(env["git_dirty"]),
        "workload_data": f"{SCENARIO_ID} seed {SEED}; scenarios fitted on {STUDY_PERIODS} periods",
        "python_build": " ".join(platform.python_build()),
        "python_compiler": platform.python_compiler(),
        # pyperf records these by default. They identify the machine and its user,
        # so results stay shareable without them.
        "hostname": "not recorded",
        "python_executable": "not recorded",
    }


def main() -> None:
    runner = pyperf.Runner(
        metadata=_metadata(),
        program_args=("-m", "benchmarks.performance"),
        add_cmdline_args=_forward_sizes,
    )
    runner.argparser.add_argument("--sizes", choices=sorted(SIZES), default="full")
    args = runner.parse_args()
    for workload in workloads(*SIZES[args.sizes]):
        runner.bench_time_func(workload.name, _time, workload)


if __name__ == "__main__":
    main()
