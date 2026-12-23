# Changelog

Notable changes for people who use the `autopricing` package. Versions follow
[Semantic Versioning](https://semver.org/). Before 1.0, a minor release may change the
public API, and this file says how to adapt.

## Unreleased

First release. AutoPricing studies the demand history of one product:

- `Observation` validates one period's price and units.
- `fit_demand` fits a mean and a linear price baseline, selects on a validation block, and
  scores the refitted choice on a final test block.
- `DemandStudy.scenarios` and `DemandStudy.scenario_batch` project units and contribution
  at prices within the fitted range.
