# First benchmark on real sales · December 2026

On the sales of a real online shop, does AutoPricing predict daily units better than ignoring
the price?

**No results yet.** The protocol below was committed before any model was fitted to this data.

## Protocol

**Known beforehand.** Rows, products, days and prices had been counted for the
[dataset catalog](../datasets.md). No model had been fitted, and no relation between price and
units had been looked at.

**Data.** [Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii), all
orders of a UK online gift retailer from 2009-12-01 to 2011-12-09. The data are observational.

### From orders to daily series

1. Count the nine days that both sheets contain once.
2. Remove rows with a price or quantity of zero or less that are not cancellations, and codes
   that are not products (not five digits with optional letters).
3. Cancel an order line if a cancellation on the same day has the same customer, product and
   price and the opposite quantity. Other cancellations are counted and ignored, because
   removing an earlier order would use information from after that day.
4. Add up the units of each product and day. The **price** of the day is the median price over
   its order lines, taking the lower of two middle values. Every line counts once, whatever its
   quantity, so that one bulk order at a discount does not set the price by its size.
5. Keep only days with a sale. The data do not say whether a product without a sale was on
   offer, or at which price. Results therefore describe units on days with at least one sale.
6. Cut the sale days of each product, from its first, into consecutive blocks of 112. Each full
   block is one series, and the remainder is dropped. No series is left out for its prices.

### Methods

Each method gets the first 98 days of a series and predicts the last 14 from their prices.

| Method | Prediction |
| --- | --- |
| `mean` | Average units over the 98 days. The reference |
| `median` | Median units over the 98 days |
| `autopricing-56` | AutoPricing, validating on the last 56 of the 98 days, as the quickstart advises |
| `autopricing-14` | AutoPricing, validating on the last 14 |
| `log-log-ols`, `ppml` | The two constant-elasticity [baselines](../benchmarks.md#methods) |

`median` is included because a few large orders pull the mean up, while the measure below
rewards predicting a typical day.

### Measures

- **Main measure.** Mean absolute error over the test days, divided by the average units over
  the 98 days so that products of any size count equally. It is called the scaled error.
- **Days scored.** AutoPricing does not predict outside the prices it was fitted on. All methods
  are scored on the same test days, those with a price inside the range of the 98 days. Series
  without such a day are counted and left out.
- **Differences** are paired by series and averaged, with a 95% normal interval that allows for
  dependence between series of the same product. It does not allow for events that affect many
  products at once, such as Christmas, so it is too narrow. Differences are therefore also shown
  by the quarter in which the test days start.
- **Also reported.** Medians, how often each method beats `mean`, how often AutoPricing chooses
  the linear model, and the share of test days scored.

### What will be concluded

1. **Does price help?** `autopricing-56` minus `mean`. *Helps* if the interval is below zero,
   *hurts* if it is above, and otherwise *no clear difference*. The size is stated either way.
2. **Does the validation advice hold?** `autopricing-56` minus `autopricing-14`. If the longer
   block hurts, the quickstart gets an exception. Otherwise the advice stays, and the report says
   whether this data supports it.
3. **Nothing about the best price.** The data have no costs and no randomized prices, so they
   cannot show contribution or the effect of changing a price.

**Sensitivity.** Everything is repeated with the average price paid (sales divided by units) as
the price of the day. A large order at a discount lowers that price and raises units at once, so
it can make price look more useful than it is. This does not change the conclusions above.
