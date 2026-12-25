# Baseline evaluation and scenario projections

## Chronological protocol

1. Use the earliest block to fit the mean observed units and an ordinary least squares
   regression of units on price. The linear baseline floors predictions at zero. When
   training prices are identical, only the mean is fitted. AutoPricing compares
   the supplied training prices directly before regression. This avoids spurious
   variation from floating-point arithmetic and preserves subcent differences.
   A new price first seen during validation cannot qualify the linear model.
2. Score candidates on the next block using mean absolute error (MAE) in observed units.
   Select the smallest MAE and prefer the mean in a tie.
3. Refit the selected candidate and the mean benchmark on both earlier blocks. Report
   their MAE on the final block. Keep the final block out of model selection and refitting.

This protocol uses a single chronological holdout. It measures errors conditional on the
prices supplied for those periods. If you revise the model or tune decisions after
reading the test results, evaluate the revision on a new holdout. Rolling-origin
evaluation is a useful extension when the history and forecast horizon support it. In a
[synthetic comparison](reports/2026-12-selection-stability.md), a longer validation block gave
most of its benefit.
See [Hyndman and Athanasopoulos, Time series cross-validation](https://otexts.com/fpp3/tscv.html).

## Interpreting contribution

For each user-supplied price, scenario contribution is
`(price - unit_cost) × projected_units` for one period. Supply the variable cost per
additional unit. Taxes, fixed costs, inventory constraints, and interactions with other
products are outside this calculation.

Scenarios accept prices within the minimum and maximum prices in the refit data.
The interval can contain prices with sparse or absent observations. Forecast error at
the observed prices does not establish the effect of changing price. Historical prices
may respond to demand expectations or coincide with promotions, seasonality, and
stockouts. Use experimental or other credible identification evidence to estimate the
effect of an intervention.

`DemandStudy.scenario_batch` computes the same associational quantities with the same
bounds as `scenarios`, as columns for many prices at once. When `model_name` is `"mean"`,
the selected model has no price response. Projected units are the same at every price,
and differences in projected contribution come from price alone. That does not show that
demand is insensitive to price. When training prices varied, a linear response was
estimated and then discarded on validation error. When they were constant, none could be
estimated. AutoPricing does not yet signal these cases separately.
