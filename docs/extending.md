# Extend AutoPricing

Choose the smallest extension that answers your question.

| You want to | Add | Where | Public API change |
| --- | --- | --- | --- |
| Test a market condition, such as few price changes | A scenario | `benchmarks/synthetic.py` | No |
| Compare another way to predict demand | A baseline | `benchmarks/methods.py` | No |
| Change what `fit_demand` can select | An estimator | `src/autopricing/demand.py` | Yes, so propose it first |

Scenarios and baselines are benchmark code. They are not part of the installed package,
so you need a source checkout. Follow the
[contribution guide](https://github.com/sciprice/autopricing/blob/main/CONTRIBUTING.md)
to set one up.

You can try a scenario or baseline without registering it. Save the first three Python
blocks below, in order, as `try_extension.py` in the repository root. Then run
`uv run --locked python try_extension.py`. CI runs every example on this page.

## Add a scenario

A scenario is a data-generating process whose true demand is known. This one asks what
happens when prices barely vary.

```python
from benchmarks.synthetic import LinearDemand, RandomizedPrices, Scenario

NARROW_PRICES = Scenario(
    id="linear-narrow-prices",
    category="robustness",
    description="Linear demand with randomized prices between 9.80 and 10.20.",
    expectation="Noise hides the price response, so validation often selects the mean.",
    demand=LinearDemand(intercept=50.0, slope=-3.0),
    prices=RandomizedPrices(low=9.8, high=10.2),
    shock_scale=6.0,
    unit_cost=2.0,
)
```

- **Write the expectation before you look at results.** It says what the scenario should
  reveal, including where AutoPricing should do badly.
- **Choose a category:** `demand`, `causal` or `robustness`. The result schema accepts no
  others.
- **Keep the Poisson rate above 0 and at most 500** at every price. The rate is
  `expected_units(price) + shock_scale × shock`, and the shock stays within ±1.74.
  Generation stops with an error outside those limits, because clipping would make the
  stated truth wrong.
- **For a new demand curve,** write a frozen dataclass with an `expected_units(price)`
  method. For a new price rule, write one with `price(rng, period_index, shock)`. Use only
  `rng.random()`, so that a seed gives the same data on every Python version.

To register it, add it to `SCENARIOS`. Do not change an existing scenario or the order of
its random draws. That changes data behind recorded results and needs a new
`GENERATOR_VERSION`.

## Add a baseline

A baseline is an independent method that the harness fits and scores like AutoPricing.
This one predicts units from the periods with the most similar prices, and assumes no
particular demand curve.

```python
from dataclasses import dataclass
from statistics import fmean

from autopricing import Observation
from benchmarks.methods import MethodInfo, MethodRejected


@dataclass(frozen=True, slots=True)
class NearestPricesFit:
    history: tuple[Observation, ...]
    neighbors: int

    def predict(self, prices):
        low = min(row.price for row in self.history)
        high = max(row.price for row in self.history)
        return tuple(self._mean_near(p) if low <= p <= high else None for p in prices)

    def _mean_near(self, price):
        nearest = sorted(self.history, key=lambda row: (abs(row.price - price), row.period))
        return fmean(row.units for row in nearest[: self.neighbors])

    def details(self):
        return {"neighbors": self.neighbors}


class NearestPrices:
    info = MethodInfo(
        name="nearest-prices",
        kind="baseline",
        estimator="Mean units of the 15 history periods with the closest prices",
        zero_handling="Zero-unit periods are kept",
        extrapolation="Abstains outside the history price range",
        identification=(
            "Price is independent of unobserved demand shifters",
            "One stationary demand curve over history and test",
            "Observed units equal demand, with no stockouts or censoring",
        ),
    )

    def fit(self, history, *, validation_size):
        if len(history) < 15:
            raise MethodRejected("at least 15 history periods are required")
        return NearestPricesFit(history, 15)
```

The harness stops if a method breaks these rules:

- **`fit` sees only the history,** meaning the training and validation periods. The harness
  keeps the test block. Use the last `validation_size` periods if you need to choose a
  setting, such as the number of neighbors.
- **`predict` returns a tuple** with one entry per price. Inside the history price range,
  each must be a finite, nonnegative number. Outside it, return `None` to abstain.
- **`details` returns finite JSON scalars,** such as estimated coefficients.
- **Names are lowercase words joined by hyphens,** and unique.

Raise `MethodRejected` when the data cannot identify the method. The harness records it as
a result. Any other exception stops the run, so that a bug never looks like a finding.

To register it, add an instance to `BASELINES`. Some tests in
`benchmarks/tests/test_baseline_harness.py` list the registered baselines and fail until
you update them. Then describe the method in the [benchmarks page](benchmarks.md#methods).

## Compare on known demand

Pass your scenario and baseline to the harness directly. It generates each seed, fits every
method on the same history and scores them the same way.

```python
from benchmarks.evaluate import evaluate_scenario
from benchmarks.synthetic import scenario_by_id

for scenario in (NARROW_PRICES, scenario_by_id("constant-elasticity-randomized")):
    result = evaluate_scenario(scenario, seeds=list(range(20)), baselines=(NearestPrices(),))
    print(scenario.id)
    for comparison in result["summary"]["comparisons"]:
        print(
            f"  {comparison['metric']}: baseline lower in {comparison['baseline_lower']}, "
            f"AutoPricing lower in {comparison['autopricing_lower']}, "
            f"tied in {comparison['tied']}"
        )
```

It prints:

```text
linear-narrow-prices
  test_mae: baseline lower in 6, AutoPricing lower in 14, tied in 0
  response_mae: baseline lower in 0, AutoPricing lower in 20, tied in 0
  grid_regret: baseline lower in 13, AutoPricing lower in 6, tied in 1
constant-elasticity-randomized
  test_mae: baseline lower in 20, AutoPricing lower in 0, tied in 0
  response_mae: baseline lower in 20, AutoPricing lower in 0, tied in 0
  grid_regret: baseline lower in 20, AutoPricing lower in 0, tied in 0
```

These counts are for synthetic data and 20 seeds. They show why each metric is reported
separately:

- **With narrow prices,** AutoPricing had the lower price-response error in every seed, yet
  the baseline more often chose the better grid price.
- **With curved demand,** the baseline had the lower error in every seed on all three
  metrics. AutoPricing's linear model does not fit that curve.

Report results like these in full, whichever method they favor. The
[metric definitions](benchmarks.md#metrics) explain what each number means.

## Test your extension

Test a scenario against the expectation you wrote. Test a baseline against a result you can
work out by hand.

```python
from datetime import date


def test_narrow_prices_often_hide_the_price_response():
    summary = evaluate_scenario(NARROW_PRICES, seeds=list(range(20)))["summary"]
    assert summary["selected_model"]["mean"] > 10


def test_nearest_prices_matches_hand_calculation():
    history = tuple(
        Observation(date(2025, 1, day), price, units)
        for day, (price, units) in enumerate([(8, 30), (9, 26), (12, 14)], start=1)
    )
    fitted = NearestPricesFit(history, neighbors=2)
    # Closest to 8.4 are 8 and 9. A price of 13 is outside the history.
    assert fitted.predict((8.4, 13)) == (28, None)
```

Also test that the method rejects data it cannot use, handles zero-unit periods as its
`info` says, and gives the same fit when later periods change. The existing tests in
`benchmarks/tests/test_methods.py` show each of these.

## Propose an estimator

`fit_demand` has no plugin interface. It compares a mean and a linear model, and a new
candidate changes results for every user. New pricing methods are also on hold while the
project hardens what it already has, except to fix a confirmed defect. So start with
evidence, not a change to the package:

1. **Add the method as a baseline** and report where it wins and loses. This needs no API
   change.
2. **Open a [proposal](https://github.com/sciprice/autopricing/issues/new/choose)** with the
   use case, the evidence, the data assumptions, the effect on existing users and an example
   of the API.
3. **Implement it after the proposal is accepted.** The candidate must:
    - fit on the training block, compete on the validation block, and refit on both only if
      it is selected;
    - never read the test block before scoring;
    - leave the mean model as the winner of ties;
    - project only within the fitted price range, with finite, nonnegative units;
    - give identical results from `scenarios` and `scenario_batch`;
    - add no runtime dependency without a separate decision.

Low prediction error does not show that a model has the right price response. See the
[methodology](methodology.md) before you describe a result as the effect of a price.

## Before you open a pull request

- Run the commands in the
  [contribution guide](https://github.com/sciprice/autopricing/blob/main/CONTRIBUTING.md#develop-locally).
- State the seeds, the command, the units and the commit behind every number.
- Report unfavorable results and rejected runs.
- Do not commit generated result files, except the raw result of a published report.
