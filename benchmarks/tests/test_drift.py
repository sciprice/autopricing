import json
from statistics import fmean

import pytest

from autopricing import fit_demand
from benchmarks import drift, rolling
from benchmarks.synthetic import scenario_by_id

BY_ID = {scenario.id: scenario for scenario in drift.SCENARIOS}


@pytest.mark.parametrize(
    "drifting, fixed",
    [("steady", "linear-randomized"), ("sparse-steady", "intermittent-randomized")],
)
def test_without_drift_the_series_match_the_benchmark(drifting, fixed):
    ours, theirs = BY_ID[drifting], scenario_by_id(fixed)
    assert ours.generate(3).sha256() == theirs.generate(3).sha256()
    assert ours.expected_units(9.0) == pytest.approx(theirs.expected_units(9.0), rel=1e-12)


def test_truth_matches_hand_calculation():
    sudden = BY_ID["response-disappears"]
    assert (sudden.units_on(69, 12.0), sudden.units_on(70, 12.0)) == (14.0, 20.0)
    assert sudden.expected_units(12.0) == 20.0

    gradual = BY_ID["level-falls"]
    assert (gradual.units_on(0, 10.0), gradual.units_on(111, 10.0)) == (32.0, 20.0)
    # Test days 98 to 111 average day 104.5: 32 - 12 x 104.5 / 111.
    assert gradual.expected_units(10.0) == pytest.approx(32 - 12 * 104.5 / 111, rel=1e-12)


@pytest.mark.parametrize("scenario", drift.SCENARIOS, ids=lambda s: s.id)
def test_demand_stays_positive_and_rules_match_autopricing(scenario):
    worst = min(
        scenario.units_on(day, price) - scenario.shock_scale * 3**0.5
        for day in range(scenario.periods)
        for price in (scenario.prices.low, scenario.prices.high)
    )
    assert worst > 0
    for seed in range(2):
        rows = scenario.generate(seed).observations
        record = rolling.evaluate_run(scenario, seed)
        for rule, size in (("single-14", 14), ("single-56", 56)):
            study = fit_demand(rows, validation_size=size, test_size=14)
            assert record["rules"][rule] == study.model_name


def test_generated_units_follow_the_drift():
    scenario = BY_ID["level-drops"]
    series = [scenario.generate(seed).observations for seed in range(60)]
    before = fmean(row.units for rows in series for row in rows[:70])
    after = fmean(row.units for rows in series for row in rows[70:])
    # Five standard errors: about 0.7 for 4,200 days and 0.8 for 2,520 days.
    assert before == pytest.approx(32.0, abs=0.7)
    assert after == pytest.approx(20.0, abs=0.9)


def test_command_line_writes_a_labeled_result(tmp_path, capsys):
    raw = tmp_path / "raw.json"
    assert drift.main(["--first-seed", "0", "--seeds", "2", "--output", str(raw)]) == 0
    result = json.loads(raw.read_text(encoding="utf-8"))
    assert result["suite"] == drift.SUITE
    assert result["configuration"]["generator_version"] == drift.GENERATOR_VERSION
    assert [s["id"] for s in result["scenarios"]] == [s.id for s in drift.SCENARIOS]
    assert capsys.readouterr().out == rolling.render(result)
