import json
from dataclasses import replace
from pathlib import Path
from random import Random
from statistics import fmean, median, pvariance

import jsonschema
import pytest

from autopricing import fit_demand
from benchmarks import evaluate
from benchmarks.evaluate import HarnessError, evaluate_run, evaluate_scenario, price_grid
from benchmarks.run import main
from benchmarks.synthetic import SCENARIOS, poisson, scenario_by_id

SCHEMA = json.loads(
    (Path(__file__).parent.parent / "schemas" / "result.schema.json").read_text(encoding="utf-8")
)


@pytest.mark.parametrize(
    "rate, draws, mean_tolerance, variance_tolerance",
    # Tolerances are about five standard errors of the sample mean and variance.
    [(4.0, 20_000, 0.075, 0.25), (120.0, 2_000, 1.25, 25.0)],
)
def test_poisson_draws_match_their_rate(rate, draws, mean_tolerance, variance_tolerance):
    rng = Random(7)
    sample = [poisson(rng, rate) for _ in range(draws)]

    assert fmean(sample) == pytest.approx(rate, abs=mean_tolerance)
    assert pvariance(sample) == pytest.approx(rate, abs=variance_tolerance)


@pytest.mark.parametrize("rate", [-1.0, float("nan"), float("inf"), 501.0])
def test_poisson_rejects_unsupported_rates(rate):
    with pytest.raises(ValueError, match="Poisson rate"):
        poisson(Random(0), rate)


def test_poisson_rate_zero_is_always_zero():
    rng = Random(0)
    assert {poisson(rng, 0.0) for _ in range(100)} == {0}


def test_ground_truth_matches_hand_calculation():
    assert scenario_by_id("linear-randomized").expected_units(10.0) == 20.0
    # 40 × (5 / 10) ** -2.5 = 40 × 2 ** 2.5 = 160 × sqrt(2)
    elastic = scenario_by_id("constant-elasticity-randomized")
    assert elastic.expected_units(5.0) == pytest.approx(160 * 2**0.5, rel=1e-12)
    assert elastic.expected_units(10.0) == pytest.approx(40.0, rel=1e-12)


def test_generation_is_reproducible_and_pinned():
    scenario = scenario_by_id("linear-randomized")
    first = scenario.generate(0)

    assert first == scenario.generate(0)
    assert first.sha256() != scenario.generate(1).sha256()
    # Pinned so any change to the generator or to Python's random() stream is visible.
    assert first.sha256() == "59d80c1b4efb3d335217a5df0227f4e481d9e5588a18c5d83625a2210afc6ec3"


@pytest.mark.parametrize("scenario", SCENARIOS, ids=lambda scenario: scenario.id)
def test_every_scenario_generates_valid_chronological_series(scenario):
    series = scenario.generate(3)
    rows = series.observations

    assert len(rows) == scenario.periods
    assert all(left.period < right.period for left, right in zip(rows, rows[1:], strict=False))
    assert all(float(row.units).is_integer() for row in rows)


def test_constant_training_price_holds_the_training_block_fixed():
    scenario = scenario_by_id("constant-training-price")
    rows = scenario.generate(0).observations
    training = rows[: scenario.periods - scenario.validation_size - scenario.test_size]

    assert {row.price for row in training} == {10.0}
    assert len({row.price for row in rows[len(training) :]}) > 1


def test_price_grid_includes_exact_bounds():
    grid = price_grid(0.1, 0.7, 7)

    assert grid[0] == 0.1 and grid[-1] == 0.7
    assert all(0.1 <= price <= 0.7 for price in grid)
    assert grid == sorted(grid)
    assert price_grid(3.0, 3.0, 5) == [3.0]
    with pytest.raises(ValueError):
        price_grid(1.0, 2.0, 1)


def test_run_reproduces_reported_errors_and_scores_against_truth():
    scenario = scenario_by_id("linear-randomized")
    run = evaluate_run(scenario, 0)
    rows = scenario.generate(0).observations
    study = fit_demand(rows, validation_size=14, test_size=14)
    test = rows[-14:]

    assert run["status"] == "ok"
    assert run["metrics"]["test_mae"] == study.test_mae
    assert run["metrics"]["oracle_mae"] == pytest.approx(
        fmean(abs(50 - 3 * row.price - row.units) for row in test), rel=1e-12
    )
    assert run["metrics"]["grid_regret"] >= 0
    assert study.min_fitted_price <= run["chosen_price"] <= study.max_fitted_price


def test_harness_stops_when_reported_values_disagree(monkeypatch):
    def misreporting_fit(rows, **kwargs):
        study = fit_demand(rows, **kwargs)
        return replace(study, mean_baseline_test_mae=study.mean_baseline_test_mae + 1)

    monkeypatch.setattr(evaluate, "fit_demand", misreporting_fit)
    with pytest.raises(HarnessError, match="mean benchmark"):
        evaluate_run(scenario_by_id("linear-randomized"), 0)


def test_constant_training_prices_never_select_a_price_response():
    result = evaluate_scenario(scenario_by_id("constant-training-price"), list(range(10)))

    assert result["summary"]["selected_model"] == {"mean": 10}


def test_confounding_separates_prediction_from_price_response():
    seeds = list(range(10))
    randomized = evaluate_scenario(scenario_by_id("linear-randomized"), seeds)["runs"]
    confounded = evaluate_scenario(scenario_by_id("linear-confounded"), seeds)["runs"]

    def middle(runs, metric):
        return median(run["metrics"][metric] for run in runs)

    # Price proxies the unobserved shock, so the held-out fit beats the interventional
    # oracle while the projected response to a price change gets worse.
    assert middle(confounded, "test_mae") < middle(confounded, "oracle_mae")
    assert middle(confounded, "response_mae") > 2 * middle(randomized, "response_mae")


def test_command_line_writes_schema_valid_json_and_csv(tmp_path, capsys):
    output, table = tmp_path / "result.json", tmp_path / "runs.csv"

    assert main(["--seeds", "2", "--output", str(output), "--csv", str(table)]) == 0

    result = json.loads(output.read_text(encoding="utf-8"))
    jsonschema.validate(result, SCHEMA, format_checker=jsonschema.FormatChecker())
    assert [scenario["id"] for scenario in result["scenarios"]] == [s.id for s in SCENARIOS]
    assert len(table.read_text(encoding="utf-8").splitlines()) == 1 + 2 * len(SCENARIOS)
    assert "Synthetic data" in capsys.readouterr().out


def test_schema_accepts_rejected_runs_and_rejects_unknown_fields():
    run = evaluate_run(scenario_by_id("linear-randomized"), 0)
    rejected = {"seed": 0, "dataset_sha256": run["dataset_sha256"], "status": "rejected"}
    validator = jsonschema.Draft202012Validator({"$defs": SCHEMA["$defs"], "$ref": "#/$defs/run"})

    message = "at least two training periods"
    methods = {"autopricing": {"status": "rejected", "message": message}}
    assert validator.is_valid({**rejected, "message": message, "methods": methods})
    assert not validator.is_valid({**rejected, "message": message})
    assert not validator.is_valid(rejected)
    assert not validator.is_valid({**run, "unexpected": 1})


def test_command_line_rejects_unknown_scenarios():
    with pytest.raises(SystemExit):
        main(["--scenario", "no-such-scenario"])
