import json
import subprocess
import sys
from pathlib import Path

import pytest

from autopricing import DemandStudy
from benchmarks.synthetic import scenario_by_id
from benchmarks.workloads import (
    FULL_CANDIDATES,
    FULL_PERIODS,
    FULL_PRODUCTS,
    SMOKE_CANDIDATES,
    SMOKE_PERIODS,
    SMOKE_PRODUCTS,
    candidate_prices,
    observations,
    study,
    workloads,
)

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]


def test_workload_names_cover_every_size_once():
    names = [workload.name for workload in workloads()]

    expected = 2 * len(FULL_PERIODS) + 2 * len(FULL_CANDIDATES) + len(FULL_PRODUCTS)
    assert len(names) == len(set(names)) == expected
    assert names[0] == "observations/112" and names[-1] == "portfolio/1000"


def test_workload_data_matches_the_scientific_scenario():
    expected = scenario_by_id("linear-randomized").generate(0).observations

    assert observations(112) == expected


@pytest.mark.parametrize(
    "workload",
    workloads(SMOKE_PERIODS, SMOKE_CANDIDATES, SMOKE_PRODUCTS),
    ids=lambda workload: workload.name,
)
def test_smoke_workloads_return_complete_results(workload):
    result = workload.call(workload.setup())

    if workload.name.startswith("fit_demand"):
        assert isinstance(result, DemandStudy)
    elif workload.name.startswith("scenario_batch"):
        assert len(result.prices) == len(result.projected_units) == workload.size
    elif workload.name.startswith("portfolio"):
        assert len(result) == workload.size
        assert all(len(projections) == 21 for projections in result)
    else:
        assert len(result) == workload.size


def test_candidate_prices_stay_inside_the_fitted_range():
    prices = candidate_prices(max(FULL_CANDIDATES))
    fitted = study()

    assert prices[0] == fitted.min_fitted_price and prices[-1] == fitted.max_fitted_price
    assert all(fitted.min_fitted_price <= price <= fitted.max_fitted_price for price in prices)


def test_pyperf_smoke_run_writes_shareable_results(tmp_path):
    output = tmp_path / "performance.json"
    command = [sys.executable, "-m", "benchmarks.performance", "--sizes", "smoke"]
    command += ["--debug-single-value", "--quiet", "-o", str(output)]

    subprocess.run(command, cwd=REPOSITORY_ROOT, check=True, capture_output=True, timeout=120)

    suite = json.loads(output.read_text(encoding="utf-8"))
    names = [benchmark["metadata"]["name"] for benchmark in suite["benchmarks"]]
    smoke = workloads(SMOKE_PERIODS, SMOKE_CANDIDATES, SMOKE_PRODUCTS)
    assert names == [workload.name for workload in smoke]
    assert suite["metadata"]["hostname"] == "not recorded"
    assert suite["metadata"]["python_executable"] == "not recorded"
    assert suite["metadata"]["workload_data"].startswith("linear-randomized seed 0")
