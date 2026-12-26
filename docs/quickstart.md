# Quickstart

Install AutoPricing with Python 3.11 or later.

```sh
pip install autopricing
```

To run the bundled example, use a source checkout and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/sciprice/autopricing.git
cd autopricing
uv sync --locked
uv run --locked python examples/synthetic_demand.py
```

The example generates one observation per day using a fixed seed, a randomly assigned
price, and a known demand relationship. It prints the selected model, held-out MAE in
units, the held-out mean benchmark, and contribution projections at three prices.

## Use your own observations

Create one `Observation(period, price, units)` per comparable period for one product.
Supply observations in strictly increasing calendar-date order. Use positive offered
prices in a single currency and nonnegative unit counts or rates. Use comparable period
length and exposure throughout. Retain zero sales when the product was available, and
account for stockouts and missing observations before fitting. Prices, units and costs
accept any real number, including `Decimal` and NumPy scalars, and AutoPricing computes
with floats. The annotations say `float`, so a type checker asks you to convert other types.

Convert single-precision columns before fitting, for example with
`round(float(price), 2)`. A `float32` price of 12.99 is really 12.98999977, so a history of
them has an upper bound just below 12.99 and rejects that price.

Call `fit_demand(rows, validation_size=14, test_size=14)` to reserve the last 14
observed periods for testing and the previous 14 for model selection. Choose block sizes
in advance based on the decision horizon and available history. A short validation block can
pick the wrong model by chance. In [synthetic tests](reports/2026-12-selection-stability.md)
with 98 days before the test block, validating on 56 days was more reliable than on 14.
If you have reason to think demand has changed, pass only recent rows, for example
`fit_demand(rows[-70:], validation_size=28, test_size=14)`. In
[tests with changing demand](reports/2026-12-recent-days.md) that usually lost less
contribution. With steady demand it lost more, so do not use it by default.

Inspect `validation_mae`, `test_mae`, and `mean_baseline_test_mae` on the result. Call
`study.scenarios([price_a, price_b], unit_cost=cost)` to compare caller-selected prices.
Use the same currency and unit basis for price and cost.

## Check a study before you use it

A study can be valid and still say nothing useful about price. Run these checks on
`study` first.

```python
low, high = study.min_fitted_price, study.max_fitted_price
at_low, at_high = study.scenarios([low, high], unit_cost=0)

if "linear" not in dict(study.validation_mae):
    print("No price response could be estimated. Did prices vary in the training periods?")
elif study.model_name == "mean":
    print("The mean predicted validation at least as well. Projected units ignore price.")
elif at_high.projected_units > at_low.projected_units:
    print("Projected units rise with price. Look for confounding first.")
elif study.test_mae >= study.mean_baseline_test_mae:
    print("The model did not beat the mean on the test periods.")
else:
    print("No warning signs. The price response is still an association.")
```

In the first two cases, projected contribution rises with price only because projected
units stay the same. Do not read that as a reason to raise prices. When units rise with
price, prices may have been set high because demand was expected to be high. Passing every
check does not show what would happen if you changed a price.

If a few large orders dominate your sales, also compare `study.test_mae` with the error of the
median of your past units. In a [benchmark on real sales](reports/2026-12-online-retail.md), the
median predicted a typical day better than AutoPricing did.

## Many candidate prices

`study.scenario_batch(prices, unit_cost=cost)` returns the same projections as
`scenarios` for a list or tuple of prices, as three aligned columns in a `ScenarioBatch`.
When prices are plain Python floats or ints, it avoids creating one object per price,
which matters for thousands of candidates. Other numbers, such as `Decimal` or NumPy
scalars, give the same results on the slower per-price path. Convert them with `float`
first to avoid that.

```python
batch = study.scenario_batch([8.0, 9.5, 11.0], unit_cost=5.0)
for price, units, contribution in zip(
    batch.prices, batch.projected_units, batch.projected_contribution, strict=True
):
    print(price, units, contribution)
```

Values and error messages match `scenarios` exactly. Other containers, such as
generators or arrays, are rejected; pass them to `scenarios` or convert them to a list.

See the [evaluation protocol and its limits](methodology.md).
