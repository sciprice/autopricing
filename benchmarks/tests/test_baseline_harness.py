import csv
import json
from dataclasses import dataclass, replace
from datetime import date, timedelta
from math import inf, nan
from pathlib import Path
from statistics import fmean, linear_regression, median

import jsonschema
import pytest

from autopricing import Observation, fit_demand
from benchmarks import evaluate
from benchmarks.evaluate import (
    METHOD_METRICS,
    HarnessError,
    evaluate_run,
    evaluate_scenario,
    evaluate_series,
)
from benchmarks.methods import BASELINES, LogLogOLS, MethodInfo, MethodRejected
from benchmarks.run import main
from benchmarks.synthetic import SyntheticSeries, scenario_by_id

SCHEMA = json.loads(
    (Path(__file__).resolve().parents[1] / "schemas" / "result.schema.json").read_text()
)
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA, format_checker=jsonschema.FormatChecker())


def spy_info(name="spy"):
    return MethodInfo(name, "baseline", "test double", "kept", "none", ())


@dataclass
class Fixed:
    """A fitted method that returns whatever the test asks for."""

    value: object = 1.0
    details_value: object = None
    length_offset: int = 0

    def predict(self, prices):
        return (self.value,) * (len(prices) + self.length_offset)

    def details(self):
        return {} if self.details_value is None else self.details_value


class Spy:
    def __init__(self, fitted=None, error=None, name="spy"):
        self.info = spy_info(name)
        self.fitted = fitted or Fixed()
        self.error = error
        self.calls = []

    def fit(self, history, *, validation_size):
        self.calls.append((history, validation_size))
        if self.error is not None:
            raise self.error
        return self.fitted


def perturbed(series, units):
    rows = list(series.observations)
    rows[-14:] = [replace(row, units=units(row)) for row in rows[-14:]]
    return SyntheticSeries(series.scenario_id, series.seed, tuple(rows))


def comparable(record):
    """Everything in a run that must not depend on the test block's units."""
    return {
        name: (
            method["details"],
            method["chosen_price"],
            {
                metric: method["metrics"][metric]
                for metric in METHOD_METRICS
                if metric.startswith(("response", "grid"))
            },
        )
        for name, method in record["methods"].items()
    } | {
        "legacy": (
            record["selected_model"],
            record["chosen_price"],
            record["metrics"]["response_mae"],
            record["metrics"]["grid_regret"],
        )
    }


def test_harness_passes_only_history_to_methods():
    scenario = scenario_by_id("linear-randomized")
    spy = Spy()
    evaluate_run(scenario, 0, baselines=(spy,))

    [(history, validation_size)] = spy.calls
    assert history == scenario.generate(0).observations[:-14]
    assert validation_size == 14


def test_future_perturbation_leaves_fits_unchanged():
    scenario = scenario_by_id("linear-randomized")
    series = scenario.generate(3)
    original = evaluate_series(scenario, series)
    for units in (lambda row: row.units + 5, lambda row: 0):
        changed = evaluate_series(scenario, perturbed(series, units))

        assert comparable(changed) == comparable(original)
        assert (
            changed["methods"]["log-log-ols"]["metrics"]["test_mae"]
            != (original["methods"]["log-log-ols"]["metrics"]["test_mae"])
        )


def test_harness_stops_when_fit_depends_on_test_block(monkeypatch):
    def peeking_fit(rows, **kwargs):
        study = fit_demand(rows, **kwargs)
        model = study._model
        return replace(study, _model=replace(model, intercept=model.intercept + 1))

    monkeypatch.setattr(evaluate, "fit_demand", peeking_fit)
    with pytest.raises(HarnessError, match="depend on the test block"):
        evaluate_run(scenario_by_id("linear-randomized"), 0)


def test_harness_stops_when_fitted_range_disagrees(monkeypatch):
    def widened_fit(rows, **kwargs):
        study = fit_demand(rows, **kwargs)
        return replace(study, min_fitted_price=study.min_fitted_price - 1)

    monkeypatch.setattr(evaluate, "fit_demand", widened_fit)
    with pytest.raises(HarnessError, match="fitted price range"):
        evaluate_run(scenario_by_id("linear-randomized"), 0)


@pytest.mark.parametrize(
    ("fitted", "message"),
    [
        (Fixed(length_offset=1), "wrong number"),
        (Fixed(nan), "invalid prediction"),
        (Fixed(inf), "invalid prediction"),
        (Fixed(-1.0), "invalid prediction"),
        (Fixed(True), "invalid prediction"),
        (Fixed("1"), "invalid prediction"),
        (Fixed(None), "abstained inside"),
        (Fixed(details_value={"x": nan}), "details"),
        (Fixed(details_value={"x": [1]}), "details"),
        (Fixed(details_value={1: 1}), "details"),
    ],
)
def test_harness_rejects_method_contract_violations(fitted, message):
    with pytest.raises(HarnessError, match=f"spy .*{message}|spy returned {message}"):
        evaluate_run(scenario_by_id("linear-randomized"), 0, baselines=(Spy(fitted),))


def test_rejected_method_is_recorded_not_raised():
    scenario = scenario_by_id("linear-randomized")
    result = evaluate_scenario(
        scenario, [0, 1], baselines=(*BASELINES, Spy(error=MethodRejected("cannot fit")))
    )

    for run in result["runs"]:
        assert run["methods"]["spy"] == {"status": "rejected", "message": "cannot fit"}
        assert run["methods"]["autopricing"]["status"] == "ok"
        assert run["methods"]["log-log-ols"]["status"] == "ok"
    assert result["summary"]["methods"]["spy"]["status"] == {"rejected": 2}
    spy_comparisons = [c for c in result["summary"]["comparisons"] if c["baseline"] == "spy"]
    assert all(c["unpaired"] == 2 and c["n"] == 0 for c in spy_comparisons)


def test_method_bugs_propagate():
    with pytest.raises(ValueError, match="bug"):
        evaluate_run(
            scenario_by_id("linear-randomized"), 0, baselines=(Spy(error=ValueError("bug")),)
        )


def test_baselines_still_run_when_autopricing_rejects():
    scenario = replace(scenario_by_id("linear-randomized"), periods=29)
    run = evaluate_run(scenario, 0)

    assert run["status"] == "rejected"
    assert run["methods"]["autopricing"] == {"status": "rejected", "message": run["message"]}
    assert run["methods"]["log-log-ols"]["status"] == "ok"


def partial_coverage_runs(scenario, seeds=range(10)):
    return [
        (seed, run)
        for seed in seeds
        if (run := evaluate_run(scenario, seed))["methods"]["autopricing"]["test_covered"] < 14
    ]


def test_coverage_is_reported_and_scored_on_the_covered_periods():
    scenario = scenario_by_id("constant-training-price")
    seed, run = partial_coverage_runs(scenario)[0]
    rows = scenario.generate(seed).observations
    history, test = rows[:-14], rows[-14:]
    low, high = min(r.price for r in history), max(r.price for r in history)
    covered = [row for row in test if low <= row.price <= high]
    record = run["methods"]["autopricing"]
    study = fit_demand(rows, validation_size=14, test_size=14)
    projected = study.scenario_batch([r.price for r in covered], unit_cost=0.0).projected_units

    assert record["test_covered"] == len(covered)
    assert record["abstained_test_periods"] == [
        row.period.isoformat() for row in test if not low <= row.price <= high
    ]
    assert record["metrics"]["test_mae"] == pytest.approx(
        fmean(abs(u - r.units) for u, r in zip(projected, covered, strict=True)), rel=1e-12
    )
    assert record["metrics"]["covered_oracle_mae"] == pytest.approx(
        fmean(abs(scenario.expected_units(r.price) - r.units) for r in covered), rel=1e-12
    )
    history_mean = fmean(r.units for r in history)
    assert record["metrics"]["covered_mean_benchmark_mae"] == pytest.approx(
        fmean(abs(history_mean - r.units) for r in covered), rel=1e-12
    )
    errors = [abs(u - r.units) for u, r in zip(projected, covered, strict=True)]
    assert record["metrics"]["test_wape"] == pytest.approx(
        sum(errors) / sum(r.units for r in covered), rel=1e-12
    )
    assert run["test_mae_verified"] is False
    assert run["methods"]["log-log-ols"]["test_covered"] == 14


def test_comparisons_pair_only_identical_abstentions():
    scenario = scenario_by_id("constant-training-price")
    result = evaluate_scenario(scenario, list(range(10)))
    partial = sum(run["methods"]["autopricing"]["test_covered"] < 14 for run in result["runs"])
    by_metric = {c["metric"]: c for c in result["summary"]["comparisons"]}

    assert partial > 0
    assert result["summary"]["methods"]["autopricing"]["test_covered"]["full_coverage_runs"] == (
        10 - partial
    )
    assert by_metric["test_mae"]["unpaired"] == partial
    assert by_metric["test_mae"]["n"] + partial == 10
    assert by_metric["response_mae"]["unpaired"] == by_metric["grid_regret"]["unpaired"] == 0


def test_linear_refit_cross_check():
    scenario = scenario_by_id("linear-randomized")
    checked = 0
    for seed in range(10):
        rows = scenario.generate(seed).observations
        history = rows[:-14]
        run = evaluate_run(scenario, seed)
        if run["selected_model"] != "linear":
            continue
        slope, intercept = linear_regression(
            [row.price for row in history], [row.units for row in history]
        )
        study = fit_demand(rows, validation_size=14, test_size=14)
        grid = [study.min_fitted_price, study.max_fitted_price]
        projected = study.scenario_batch(grid, unit_cost=0.0).projected_units
        assert projected == pytest.approx(
            [max(0.0, intercept + slope * p) for p in grid], rel=1e-12
        )
        checked += 1
    assert checked > 0


def method_medians(scenario_id, metric, seeds=range(10)):
    runs = [evaluate_run(scenario_by_id(scenario_id), seed) for seed in seeds]
    return tuple(
        median(run["methods"][name]["metrics"][metric] for run in runs)
        for name in ("autopricing", "log-log-ols")
    ), runs


def test_misspecified_autopricing_loses_on_constant_elasticity():
    # Expected by design: log-log OLS is well specified for this curve and AutoPricing's
    # mean and linear candidates are not. A prototype gave medians of about 19.1 and
    # 1.35. This keeps the unfavorable result visible; it is not an acceptance threshold.
    (ours, theirs), _ = method_medians("constant-elasticity-randomized", "response_mae")
    assert theirs < 0.25 * ours


def test_intermittent_zeros_are_excluded_and_reported():
    # Dropping zeros overstates demand when they are frequent, so the baseline is
    # expected to lose here. A prototype gave medians of about 0.145 and 0.54.
    (ours, theirs), runs = method_medians("intermittent-randomized", "response_mae")
    assert all(
        run["methods"]["log-log-ols"]["details"]["excluded_zero_periods"] > 0 for run in runs
    )
    assert theirs > ours


def test_evaluation_is_deterministic():
    scenario = scenario_by_id("intermittent-randomized")
    assert evaluate_run(scenario, 4) == evaluate_run(scenario, 4)


def test_command_line_records_methods(tmp_path, capsys):
    output, table = tmp_path / "result.json", tmp_path / "runs.csv"
    assert main(["--seeds", "2", "--output", str(output), "--csv", str(table)]) == 0

    result = json.loads(output.read_text())
    VALIDATOR.validate(result)
    assert result["schema_version"] == "2"
    assert [m["name"] for m in result["configuration"]["methods"]] == [
        "autopricing",
        "log-log-ols",
        "ppml",
    ]
    with table.open(newline="") as handle:
        header = next(csv.reader(handle))
    assert header[:7] == [
        "scenario",
        "category",
        "seed",
        "dataset_sha256",
        "status",
        "selected_model",
        "test_mae_verified",
    ]
    assert "log-log-ols.test_mae" in header
    assert "no combined score" in capsys.readouterr().out

    assert main(["--list"]) == 0
    assert "log-log-ols" in capsys.readouterr().out


def valid_method_run():
    run = evaluate_run(scenario_by_id("linear-randomized"), 0)
    return run, run["methods"]["log-log-ols"]


@pytest.mark.parametrize(
    "corrupt",
    [
        lambda m: m.update(unknown=1),
        lambda m: m["metrics"].pop("covered_oracle_mae"),
        lambda m: m.pop("test_covered"),
        lambda m: (m.clear(), m.update(status="rejected")),
    ],
    ids=["unknown-field", "missing-metric", "missing-coverage", "rejected-without-message"],
)
def test_schema_rejects_malformed_method_records(corrupt):
    run, method = valid_method_run()
    run_schema = {"$ref": "#/$defs/run", "$defs": SCHEMA["$defs"]}
    validator = jsonschema.Draft202012Validator(run_schema)
    assert validator.is_valid(run)
    corrupt(method)
    assert not validator.is_valid(run)


def method_run(test_mae, response_mae, grid_regret, abstained=(), status="ok"):
    if status != "ok":
        return {"status": status, "message": "no"}
    return {
        "status": "ok",
        "abstained_test_periods": list(abstained),
        "metrics": {"test_mae": test_mae, "response_mae": response_mae, "grid_regret": grid_regret},
    }


def test_comparison_counts_go_the_right_way():
    runs = [
        {"methods": {"autopricing": method_run(2, 2, 2), "b": method_run(1, 1, 1)}},
        {"methods": {"autopricing": method_run(1, 1, 1), "b": method_run(2, 2, 2)}},
        {"methods": {"autopricing": method_run(1, 1, 0), "b": method_run(1, 1, 1e-12)}},
        {"methods": {"autopricing": method_run(1, 1, 1), "b": method_run(0, 0, 0, status="x")}},
        # Equal coverage counts on different periods: test_mae is unpaired.
        {"methods": {"autopricing": method_run(1, 3, 3, ["d"]), "b": method_run(0, 1, 1, ["e"])}},
    ]
    by_metric = {c["metric"]: c for c in evaluate._compare(runs, ["b"])}
    counts = ("baseline_lower", "autopricing_lower", "tied", "unpaired", "n")

    assert [by_metric["test_mae"][key] for key in counts] == [1, 1, 1, 2, 3]
    assert [by_metric["response_mae"][key] for key in counts] == [2, 1, 1, 1, 4]
    assert [by_metric["grid_regret"][key] for key in counts] == [2, 1, 1, 1, 4]


def test_comparisons_match_the_per_run_metrics():
    result = evaluate_scenario(scenario_by_id("constant-elasticity-randomized"), list(range(6)))
    response = [c for c in result["summary"]["comparisons"] if c["metric"] == "response_mae"]

    assert [c["baseline"] for c in response] == ["log-log-ols", "ppml"]
    for comparison in response:
        pairs = [
            (
                run["methods"]["autopricing"]["metrics"]["response_mae"],
                run["methods"][comparison["baseline"]]["metrics"]["response_mae"],
            )
            for run in result["runs"]
        ]
        # PPML is correctly specified for this curve and log-log OLS nearly so, apart from a
        # small retransformation bias under Poisson counts; the linear AutoPricing model is not.
        assert comparison["baseline_lower"] == sum(b < a for a, b in pairs) == 6


def test_rejection_must_not_depend_on_the_test_block(monkeypatch):
    def rejecting_fit(rows, **kwargs):
        raise ValueError("rejected only with the test block")

    monkeypatch.setattr(evaluate, "fit_demand", rejecting_fit)
    with pytest.raises(HarnessError, match="rejection depends on the test block"):
        evaluate_run(scenario_by_id("linear-randomized"), 0)


def test_isolation_compares_validation_scores(monkeypatch):
    def misreporting_fit(rows, **kwargs):
        study = fit_demand(rows, **kwargs)
        scores = tuple((name, mae + 1) for name, mae in study.validation_mae)
        return replace(study, validation_mae=scores)

    monkeypatch.setattr(evaluate, "fit_demand", misreporting_fit)
    with pytest.raises(HarnessError, match="depend on the test block"):
        evaluate_run(scenario_by_id("linear-randomized"), 0)


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"periods": 14}, "at least two training periods"),
        ({"periods": 10}, "at least two training periods"),
        ({"test_size": 0}, "test_size must be a positive integer"),
        ({"test_size": -1}, "test_size must be a positive integer"),
        ({"test_size": True}, "test_size must be a positive integer"),
        ({"test_size": 14.0}, "test_size must be a positive integer"),
        ({"validation_size": 0}, "validation_size must be a positive integer"),
    ],
)
def test_invalid_splits_are_recorded_as_rejected(changes, message):
    run = evaluate_run(replace(scenario_by_id("linear-randomized"), **changes), 0)

    assert run["status"] == "rejected"
    assert message in run["message"]
    assert run["methods"]["autopricing"] == {"status": "rejected", "message": run["message"]}
    run_schema = {"$ref": "#/$defs/run", "$defs": SCHEMA["$defs"]}
    assert jsonschema.Draft202012Validator(run_schema).is_valid(run)


@pytest.mark.parametrize(
    "names",
    [("autopricing",), ("spy", "spy"), ("Log_Log",)],
    ids=["reserved", "duplicate", "pattern"],
)
def test_invalid_method_names_stop_the_harness(names):
    baselines = tuple(Spy(name=name) for name in names)
    with pytest.raises(HarnessError, match="baseline names"):
        evaluate_run(scenario_by_id("linear-randomized"), 0, baselines=baselines)


def test_huge_integer_outputs_are_contract_violations():
    for fitted in (Fixed(10**400), Fixed(details_value={"x": 10**400})):
        with pytest.raises(HarnessError, match="spy returned"):
            evaluate_run(scenario_by_id("linear-randomized"), 0, baselines=(Spy(fitted),))


def test_log_log_ols_rejects_fits_that_overflow_inside_the_history_range():
    start = date(2025, 1, 1)
    rows = tuple(
        Observation(
            start + timedelta(days=i),
            1.0 if i % 2 == 0 else 2.0,
            (1e-300 if i % 4 == 0 else 1e300) if i % 2 == 0 else 1e300,
        )
        for i in range(36)
    )
    with pytest.raises(MethodRejected, match="overflow inside the history price range"):
        LogLogOLS().fit(rows, validation_size=4)
