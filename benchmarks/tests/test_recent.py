import json

import pytest

from autopricing import Observation, fit_demand
from benchmarks import drift, recent, rolling

BY_ID = {scenario.id: scenario for scenario in drift.SCENARIOS}


def test_each_rule_matches_a_user_passing_fewer_rows():
    scenario = BY_ID["level-falls"]
    for seed in range(3):
        rows = scenario.generate(seed).observations
        record = recent.evaluate_run(scenario, seed)["rules"]
        for rule, (days, validation) in recent.RULES.items():
            study = fit_demand(rows[98 - days :], validation_size=validation, test_size=14)
            assert record[rule]["selected_model"] == study.model_name
            assert study.min_fitted_price <= record[rule]["chosen_price"] <= study.max_fitted_price


def test_the_reference_makes_the_same_choice_as_the_earlier_reports():
    for scenario in drift.SCENARIOS:
        ours = recent.evaluate_run(scenario, 1)["rules"]["all-98"]["selected_model"]
        assert ours == rolling.evaluate_run(scenario, 1)["rules"]["single-56"]


def test_losses_are_shares_of_the_best_available_price():
    for scenario in drift.SCENARIOS:
        for seed in range(3):
            for result in recent.evaluate_run(scenario, seed)["rules"].values():
                assert 0 <= result["contribution_lost"] < 1


class _Changed(drift.DriftScenario):
    """The same series with different units on the days given by ``changed``."""

    __slots__ = ()
    changed = range(0)

    def generate(self, seed):
        series = super().generate(seed)
        rows = tuple(
            Observation(r.period, r.price, r.units * 3 + 40) if day in self.changed else r
            for day, r in enumerate(series.observations)
        )
        return drift.SyntheticSeries(self.id, seed, rows)


def _with_changed_days(days):
    base = BY_ID["steady"]
    kind = type("_Case", (_Changed,), {"__slots__": (), "changed": days})
    return kind(base.id, base.description, base.start, base.end)


def test_test_days_do_not_affect_choices_and_old_days_do_not_affect_recent_rules():
    keys = ("selected_model", "chosen_price", "contribution_lost", "response_error")
    for seed in range(3):
        base = recent.evaluate_run(_with_changed_days(range(0)), seed)["rules"]
        future = recent.evaluate_run(_with_changed_days(range(98, 112)), seed)["rules"]
        for rule in recent.RULES:
            assert [base[rule][k] for k in keys] == [future[rule][k] for k in keys]
        old = recent.evaluate_run(_with_changed_days(range(42)), seed)["rules"]
        assert old["recent-56"] == base["recent-56"]
        assert old["recent-28"] == base["recent-28"]
        assert old["all-98"] != base["all-98"]


@pytest.mark.parametrize(
    "interval, expected",
    [
        ((-1, -2, -0.1), "helps"),
        ((1, 0.1, 2), "hurts"),
        ((0, -1, 1), "unclear"),
        ((0, 0, 0), "unclear"),
    ],
)
def test_verdict(interval, expected):
    assert recent.verdict(interval) == expected


def test_command_line_writes_and_renders_the_result(tmp_path, capsys):
    raw = tmp_path / "raw.json"
    assert recent.main(["--first-seed", "0", "--seeds", "2", "--output", str(raw)]) == 0
    printed = capsys.readouterr().out
    result = json.loads(raw.read_text(encoding="utf-8"))
    assert result["suite"] == recent.SUITE
    assert printed == recent.render(result)
    assert recent.main(["--render", str(raw)]) == 0
    assert capsys.readouterr().out == printed
