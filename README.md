# AutoPricing

[![AutoPricing CI](https://github.com/sciprice/autopricing/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/sciprice/autopricing/actions/workflows/ci.yml)

**Automated Machine Learning for Pricing**

AutoPricing is the flagship project of **SciPrice** · *The Science of Pricing*.

[Documentation](https://sciprice.github.io/autopricing/) ·
[Quickstart](https://sciprice.github.io/autopricing/quickstart/) ·
[Methodology](https://sciprice.github.io/autopricing/methodology/) ·
[Benchmarks](https://sciprice.github.io/autopricing/benchmarks/) ·
[Roadmap](https://github.com/sciprice/autopricing/blob/main/ROADMAP.md)

## What works today

AutoPricing is pre-alpha. It studies the demand history of one product:

1. **Fit** two baselines on the earliest periods: mean units, and a linear regression of
   units on price.
2. **Select** the one with the lower error on the next block of periods.
3. **Test** the refitted choice on the final block, which plays no part in selection or
   fitting.
4. **Project** units and contribution at prices you supply, within the range of prices
   used for fitting.

The package has no runtime dependencies. It does not yet estimate elasticities, recommend
an optimal price, or handle several products, promotions or stockouts.

## Quickstart

AutoPricing is not on PyPI yet, so run it from a source checkout. You need Python 3.11 or
later and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/sciprice/autopricing.git
cd autopricing
uv sync --locked
```

Save this as `quickstart.py` and run it with `uv run --locked python quickstart.py`. It
generates 84 days of synthetic sales at random prices, where true mean demand is
`120 - 7 * price` units per day.

```python
from datetime import date, timedelta
from random import Random

from autopricing import Observation, fit_demand

rng = Random(2026)
history = []
for day in range(84):
    price = rng.choice([8, 9, 10, 11, 12])
    units = max(0, round(120 - 7 * price + rng.gauss(0, 4)))
    history.append(Observation(date(2025, 1, 1) + timedelta(days=day), price, units))

study = fit_demand(history, validation_size=14, test_size=14)
print(f"Selected model: {study.model_name}")
print(f"Test error: {study.test_mae:.2f} units (mean benchmark {study.mean_baseline_test_mae:.2f})")

for scenario in study.scenarios([8, 10, 12], unit_cost=5):
    print(
        f"Price {scenario.price}: {scenario.projected_units:.1f} units, "
        f"contribution {scenario.projected_contribution:.0f}"
    )
```

It prints:

```text
Selected model: linear
Test error: 4.35 units (mean benchmark 10.51)
Price 8: 64.1 units, contribution 192
Price 10: 49.2 units, contribution 246
Price 12: 34.3 units, contribution 240
```

CI runs this code on every supported Python version and compares its output with the
block above.

## Read the results with care

- **Projections carry estimation error.** In the quickstart, the projections rank a price
  of 10 above 12. The true mean contributions are 250 and 252, so 12 is slightly better.
- **Low test error does not validate a price change.** Historical prices may follow demand,
  promotions, seasonality or stockouts. Projections describe the fitted association, not
  the effect of changing a price. Confirm that effect with an experiment or other credible
  identification evidence.
- **The baselines are simple.** On synthetic data with constant-elasticity demand, a
  log-log regression recovers the price response far better than AutoPricing does. The
  [roadmap](https://github.com/sciprice/autopricing/blob/main/ROADMAP.md#findings-from-the-first-baseline-comparison) records this and other
  unfavorable results.

## Use your own data

Supply one `Observation(period, price, units)` per period for a single product, in date
order, with comparable period lengths. Keep periods with zero sales if the product was
available. See the
[quickstart guide](https://sciprice.github.io/autopricing/quickstart/#use-your-own-observations)
for the data requirements and for projecting many prices at once.

## Contribute

Read the [contribution guide](https://github.com/sciprice/autopricing/blob/main/CONTRIBUTING.md), [governance](https://github.com/sciprice/autopricing/blob/main/GOVERNANCE.md),
[community standards](https://github.com/sciprice/autopricing/blob/main/CODE_OF_CONDUCT.md) and [security policy](https://github.com/sciprice/autopricing/blob/main/SECURITY.md).

AutoPricing is licensed under the [Apache License 2.0](https://github.com/sciprice/autopricing/blob/main/LICENSE). To cite it, use
[CITATION.cff](https://github.com/sciprice/autopricing/blob/main/CITATION.cff).
