import re
from datetime import date, timedelta
from pathlib import Path
from random import Random

import pytest

from autopricing import Observation, fit_demand

GUIDE = Path(__file__).resolve().parent.parent / "docs" / "quickstart.md"
PRICES = [8, 9, 10, 11, 12]


def guide_blocks():
    text = GUIDE.read_text(encoding="utf-8")
    return re.findall(r"^```python\n(.*?)^```$", text, flags=re.DOTALL | re.MULTILINE)


def study_of(demand, *, constant_training=False, last_test_units=None):
    rng = Random(2026)
    rows = []
    for day in range(84):
        price = 10 if constant_training and day < 56 else rng.choice(PRICES)
        units = demand(price, rng)
        if last_test_units is not None and day >= 70:
            units = last_test_units(price)
        rows.append(Observation(date(2025, 1, 1) + timedelta(days=day), price, units))
    return fit_demand(rows, validation_size=14, test_size=14)


def falling(price, rng):
    return 120 - 7 * price + rng.gauss(0, 4)


@pytest.mark.parametrize(
    "study, message",
    [
        (study_of(falling), "No warning signs"),
        (study_of(falling, constant_training=True), "No price response could be estimated"),
        (study_of(lambda price, rng: 50), "The mean predicted validation at least as well"),
        (study_of(lambda price, rng: 7 * price + rng.gauss(0, 4)), "Projected units rise"),
        (study_of(falling, last_test_units=lambda price: 7 * price), "did not beat the mean"),
    ],
    ids=["usable", "constant-price", "mean-selected", "upward", "test-failure"],
)
def test_study_checks_report_each_problem(study, message, capsys):
    (checks,) = (block for block in guide_blocks() if "validation_mae" in block)
    exec(checks, {"study": study})
    assert message in capsys.readouterr().out


def test_batch_example_runs(capsys):
    (batch,) = (block for block in guide_blocks() if "scenario_batch" in block)
    exec(batch, {"study": study_of(falling)})
    assert len(capsys.readouterr().out.splitlines()) == 3
