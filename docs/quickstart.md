# Quickstart

With Python 3.11 or later and [uv](https://docs.astral.sh/uv/) installed, run the example
from the source checkout.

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
account for stockouts and missing observations before fitting.

Call `fit_demand(rows, validation_size=14, test_size=14)` to reserve the last 14
observed periods for testing and the previous 14 for model selection. Choose block sizes
in advance based on the decision horizon and available history. Inspect `validation_mae`,
`test_mae`, and `mean_baseline_test_mae` on the result. Call
`study.scenarios([price_a, price_b], unit_cost=cost)` to compare caller-selected prices.
Use the same currency and unit basis for price and cost.

See the [evaluation protocol and its limits](methodology.md).
