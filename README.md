# AutoPricing

**Automated Machine Learning for Pricing**

AutoPricing is the flagship project of **SciPrice** · *The Science of Pricing*.

[Documentation](https://sciprice.github.io/autopricing/) · [Repository](https://github.com/sciprice/autopricing)

## What works today

AutoPricing evaluates two price-only demand baselines for a single product. It selects by
chronological validation error, reports performance on a separate test block, and computes
illustrative contribution for candidate prices within the fitted price range.

## Run the synthetic example

Requires Python 3.11 or later and [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/sciprice/autopricing.git
cd autopricing
uv sync --locked
uv run --locked python examples/synthetic_demand.py
```

The example uses generated data with a known price–demand relationship. Historical sales may
reflect promotions, availability, seasonality, or feedback from previous pricing decisions.
Scenario projections assume the fitted relationship carries forward. Treat them as research
outputs, and validate the effect of any actual price change separately.

## Project participation

See the [hardening roadmap](ROADMAP.md) and read the [contribution guide](CONTRIBUTING.md), [governance](GOVERNANCE.md),
[community standards](CODE_OF_CONDUCT.md), and [security policy](SECURITY.md).
AutoPricing is licensed under the [Apache License 2.0](LICENSE). To cite it, use
[CITATION.cff](CITATION.cff).
