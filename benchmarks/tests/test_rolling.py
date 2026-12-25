from dataclasses import replace
from math import sqrt

import pytest

from autopricing import fit_demand
from benchmarks import rolling
from benchmarks.evaluate import HarnessError
from benchmarks.evaluate import evaluate_run as evaluate_official
from benchmarks.synthetic import scenario_by_id


def test_protocol_sizes_cover_the_same_validation_days():
    scenario = scenario_by_id("linear-randomized")
    history = scenario.periods - scenario.test_size
    assert rolling.ORIGINS[-1] + rolling.FOLD_SIZE == history == 98
    covered = [d for o in rolling.ORIGINS for d in range(o, o + rolling.FOLD_SIZE)]
    assert covered == list(range(42, 98))


@pytest.mark.parametrize(
    "scores, expected",
    [
        ([{"mean": 2.0, "linear": 1.0}], "linear"),
        ([{"mean": 1.0, "linear": 1.0}], "mean"),
        ([{"mean": 1.0}], "mean"),
        # One bad origin outweighs three small wins: averages 2.0 and 2.5.
        ([{"mean": 2.0, "linear": 1.5}] * 3 + [{"mean": 2.0, "linear": 5.5}], "mean"),
        # The linear model must be available at every origin.
        ([{"mean": 9.0}, {"mean": 9.0, "linear": 0.0}], "mean"),
    ],
)
def test_choose(scores, expected):
    assert rolling.choose(scores) == expected


@pytest.mark.parametrize("scenario", rolling.STUDY_SCENARIOS, ids=lambda s: s.id)
def test_single_rules_and_scores_match_the_official_fit(scenario):
    for seed in range(3):
        record = rolling.evaluate_run(scenario, seed)
        rows = scenario.generate(seed).observations
        for rule, size in (("single-14", 14), ("single-56", 56)):
            study = fit_demand(rows, validation_size=size, test_size=14)
            assert record["rules"][rule] == study.model_name
        official = evaluate_official(scenario, seed)["methods"]["autopricing"]["metrics"]
        for metric in rolling.METRICS:
            assert rolling.outcome(record, "single-14", metric) == pytest.approx(
                official[metric], rel=1e-9, abs=1e-9
            )
        assert record["origins"][-1] == record["rules"]["single-14"]


def test_later_data_does_not_change_earlier_origins():
    history = scenario_by_id("linear-randomized").generate(1).observations[:98]
    changed = history[:84] + tuple(replace(r, units=r.units * 50 + 7) for r in history[84:])
    before, after = rolling.select(history), rolling.select(changed)
    assert before["origins"][:3] == after["origins"][:3]
    with pytest.raises(HarnessError, match="98 history"):
        rolling.select(scenario_by_id("linear-randomized").generate(1).observations)


def test_constant_training_prices_leave_only_the_mean():
    record = rolling.evaluate_run(scenario_by_id("constant-training-price"), 0)
    assert record["origins"] == ["mean"] * 4
    assert set(record["rules"].values()) == {"mean"}


def test_paired_interval_matches_hand_calculation():
    runs = [
        {
            "rules": {"single-14": "mean", "rolling-4x14": "linear"},
            "models": {"mean": {"m": 5.0}, "linear": {"m": 5.0 + d}},
        }
        for d in (-3.0, -1.0, 1.0)
    ]
    # Mean -1, sample standard deviation 2.
    center, low, high = rolling.paired(runs, "rolling-4x14", "single-14", "m")
    assert center == pytest.approx(-1.0)
    assert (low, high) == pytest.approx((-1 - 1.96 * 2 / sqrt(3), -1 + 1.96 * 2 / sqrt(3)))


def test_no_price_response_truth_is_flat():
    assert {rolling.NO_PRICE_RESPONSE.expected_units(p) for p in (8.0, 10.0, 12.0)} == {20.0}


def test_render_prints_a_table_row_per_scenario(capsys, tmp_path):
    raw = tmp_path / "raw.json"
    assert rolling.main(["--first-seed", "0", "--seeds", "2", "--output", str(raw)]) == 0
    printed = capsys.readouterr().out
    assert printed.count("| `no-price-response` |") == 7
    assert rolling.main(["--render", str(raw)]) == 0
    assert capsys.readouterr().out == printed
