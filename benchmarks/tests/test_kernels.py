import numpy as np
import pytest

from benchmarks import kernels
from benchmarks.kernels import (
    SMOKE_KERNEL_SIZES,
    STRATEGIES,
    kernel_prices,
    kernel_rows,
    kernel_workloads,
    linear_case,
)
from benchmarks.profiling import main as profiling_main


def test_kernel_study_selects_the_linear_model():
    seed, study, intercept, slope = linear_case()

    assert study.model_name == "linear"
    assert slope < 0 < intercept
    assert seed == 1


def test_projection_strategies_match_the_public_api_exactly():
    prices = kernel_prices(1_000)
    expected = kernels.project_objects(prices)
    units = [scenario.projected_units for scenario in expected]
    contribution = [scenario.projected_contribution for scenario in expected]

    # Same IEEE operations in the same order, so results are bitwise identical.
    assert kernels.project_lists(prices) == (units, contribution)
    numpy_units, numpy_contribution = kernels.project_numpy_convert(prices)
    assert numpy_units.tolist() == units
    assert numpy_contribution.tolist() == contribution


def test_public_batch_projection_matches_the_list_kernel_exactly():
    prices = kernel_prices(1_000)
    batch = linear_case()[1].scenario_batch(prices, unit_cost=kernels.UNIT_COST)

    assert kernels.project_lists(prices) == (
        list(batch.projected_units),
        list(batch.projected_contribution),
    )


@pytest.mark.parametrize("project", [kernels.project_lists, kernels.project_numpy_convert])
def test_projection_strategies_reject_prices_outside_fitted_bounds(project):
    study = linear_case()[1]
    with pytest.raises(ValueError, match="fitted price bounds"):
        project((study.min_fitted_price, study.max_fitted_price + 0.01))
    with pytest.raises(ValueError, match="finite"):
        project((study.min_fitted_price, float("nan")))


def test_reduction_strategies_agree_within_tolerance():
    rows = kernel_rows(1_000)
    columns = ([row.price for row in rows], [row.units for row in rows])
    arrays = (np.array(columns[0]), np.array(columns[1]))

    # fmean is correctly rounded. NumPy's pairwise summation differs by a few ulps.
    assert kernels.mean_lists(columns[1]) == kernels.mean_objects(rows)
    assert kernels.mean_numpy(arrays[1]) == pytest.approx(kernels.mean_objects(rows), rel=1e-12)
    assert kernels.mean_numpy_convert(rows) == pytest.approx(kernels.mean_objects(rows), rel=1e-12)
    expected = kernels.ols_objects(rows)
    assert kernels.ols_lists(columns) == expected
    assert kernels.ols_numpy(arrays) == pytest.approx(expected, rel=1e-9)
    assert kernels.ols_numpy_convert(rows) == pytest.approx(expected, rel=1e-9)


def test_every_kernel_strategy_runs_for_every_operation():
    selected = kernel_workloads(SMOKE_KERNEL_SIZES)

    assert len(selected) == 3 * len(STRATEGIES) * len(SMOKE_KERNEL_SIZES)
    for workload in selected:
        assert workload.call(workload.setup()) is not None


def test_profiling_reports_named_workloads(capsys):
    assert profiling_main(["--workload", "scenarios/21", "--top", "3"]) == 0

    output = capsys.readouterr().out
    assert output.startswith("== scenarios/21")
    assert " src/autopricing/demand.py" in output


def test_profiling_rejects_unknown_workloads():
    with pytest.raises(SystemExit):
        profiling_main(["--workload", "no-such-workload"])
