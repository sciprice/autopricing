# First benchmark on real sales · December 2026

On the sales of a real online shop, does AutoPricing predict daily units better than ignoring
the price?

**Conclusion.** Yes, but modestly, and simpler alternatives did better. On 2,912 series from
1,700 products, AutoPricing's error was 3.8 points lower than that of average sales (82.1%
against 85.9% of average daily units). Predicting the median of past sales gave 71.6%, and the
two constant-elasticity baselines also beat AutoPricing.

| Method | Average error | Compared with average sales |
| --- | --- | --- |
| Median of past sales, ignores price | 71.6% | 14.2 points lower |
| Poisson baseline, `ppml` | 76.1% | 9.9 points lower |
| Log-log baseline | 78.7% | 7.3 points lower |
| **AutoPricing** | **82.1%** | **3.8 points lower** |
| Average of past sales, ignores price | 85.9% | Reference |

The log-log and Poisson baselines could not be fitted to 16 series whose price never changed.

- **Every method was far off.** Daily sales here are uneven: a few large orders make some days
  many times bigger than others.
- **Why the median did so well.** It describes a typical day, which is what this error measure
  rewards. It is the wrong number for total sales or stock, because it leaves out the large
  orders. AutoPricing predicts average units.
- **Validation length made no difference.** Validating on 56 days or 14 gave the same error
  (+0.0 points, -0.3 to +0.3). The quickstart's advice stays, but this data does not support it.
- **This does not show that changing a price changes sales.** The price of a day comes from that
  day's orders, so it also reflects who ordered.

**What to do.** Before you rely on AutoPricing for sales with occasional large orders, compare
its error with that of the median of your past sales.

## Protocol

This section was [committed before any model was fitted](https://github.com/sciprice/autopricing/commit/e4abeb7)
to this data.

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

<!-- results:start -->

## Provenance

| Item | Value |
| --- | --- |
| AutoPricing | 0.1.0 |
| Benchmark code | [fd4d364](https://github.com/sciprice/autopricing/commit/fd4d364bafa4632b2e6a51d5f86b79121e7763d0), no local changes |
| Data | UCI Online Retail II, archive SHA-256 `572e36277c23…` |
| Python | CPython 3.14.6 |
| Platform | macOS-27.2.1-arm64-arm-64bit-Mach-O |
| Run at | 2026-12-26T14:01:55+00:00 |

## Results

### From orders to daily series

| Step | Count |
| --- | --- |
| Rows in both sheets | 1,067,371 |
| Repeated on the second sheet | 22,523 |
| Cancellations | 19,165 |
| Price or quantity of zero or less | 6,029 |
| Not a product | 4,709 |
| Orders cancelled the same day | 1,587 |
| Order lines used | 1,013,358 |
| Product-days | 529,286 |
| Products | 4,702 |

| Item | Value |
| --- | --- |
| Series | 2,912 from 1,700 products |
| Test days scored | 40,345 of 40,768 (99%) |
| Series without a scored day | 0 |
| Series with one price in the history | 16 |
| `autopricing-56` chose the linear model | 69% |
| `autopricing-14` chose the linear model | 62% |

### The two questions

Differences in scaled error, in percentage points. Negative means `autopricing-56` was
more accurate. The 95% intervals are in parentheses.

| Question | `autopricing-56` minus | Points | Verdict |
| --- | --- | --- | --- |
| Does price help? | `mean` | -3.8 (-4.2 to -3.3) | helps |
| Does the longer validation block help? | `autopricing-14` | +0.0 (-0.3 to +0.3) | no clear difference |

### Scaled error of each method

*Better* and *Worse* are the shares of series in which a method beat or lost to `mean`.

| Method | Series | Average | Median |
| --- | --- | --- | --- |
| `mean` | 2912 | 85.9% | 71.4% |
| `median` | 2912 | 71.6% | 56.1% |
| `autopricing-56` | 2912 | 82.1% | 68.9% |
| `autopricing-14` | 2912 | 82.1% | 69.0% |
| `log-log-ols` | 2896 | 78.7% | 64.1% |
| `ppml` | 2896 | 76.1% | 62.7% |

| Method | Minus `mean` | Better | Worse |
| --- | --- | --- | --- |
| `median` | -14.2 (-14.9 to -13.5) | 79% | 19% |
| `autopricing-56` | -3.8 (-4.2 to -3.3) | 45% | 23% |
| `autopricing-14` | -3.8 (-4.2 to -3.3) | 42% | 19% |
| `log-log-ols` | -7.3 (-8.5 to -6.0) | 76% | 23% |
| `ppml` | -9.9 (-10.9 to -8.9) | 76% | 24% |

### By quarter

| Test days start | Series | Minus `mean` | Minus `autopricing-14` |
| --- | --- | --- | --- |
| 2010 Q2 | 343 | -1.8 (-2.4 to -1.1) | +0.0 (-0.5 to +0.6) |
| 2010 Q3 | 354 | -2.4 (-3.3 to -1.5) | -0.0 (-0.6 to +0.6) |
| 2010 Q4 | 544 | -5.8 (-6.9 to -4.7) | +0.3 (-0.7 to +1.3) |
| 2011 Q1 | 442 | -4.6 (-5.8 to -3.4) | +0.0 (-0.5 to +0.6) |
| 2011 Q2 | 409 | -3.9 (-5.1 to -2.7) | -0.2 (-0.7 to +0.4) |
| 2011 Q3 | 493 | -3.1 (-4.1 to -2.1) | -0.1 (-1.0 to +0.8) |
| 2011 Q4 | 327 | -3.7 (-4.8 to -2.5) | -0.2 (-0.9 to +0.5) |

### Sensitivity: the average price paid as the price of the day

| Item | Value |
| --- | --- |
| Series | 2,912 from 1,700 products |
| Test days scored | 40,232 of 40,768 (99%) |
| Series without a scored day | 0 |
| Series with one price in the history | 11 |
| `autopricing-56` chose the linear model | 73% |
| `autopricing-14` chose the linear model | 67% |

| Question | `autopricing-56` minus | Points | Verdict |
| --- | --- | --- | --- |
| Does price help? | `mean` | -5.0 (-5.5 to -4.5) | helps |
| Does the longer validation block help? | `autopricing-14` | +0.0 (-0.3 to +0.3) | no clear difference |

| Method | Series | Average | Median |
| --- | --- | --- | --- |
| `mean` | 2912 | 84.0% | 70.9% |
| `median` | 2912 | 69.7% | 55.4% |
| `autopricing-56` | 2912 | 79.0% | 67.4% |
| `autopricing-14` | 2912 | 79.0% | 67.5% |
| `log-log-ols` | 2901 | 73.1% | 60.1% |
| `ppml` | 2901 | 70.9% | 59.6% |

| Method | Minus `mean` | Better | Worse |
| --- | --- | --- | --- |
| `median` | -14.3 (-15.0 to -13.6) | 80% | 19% |
| `autopricing-56` | -5.0 (-5.5 to -4.5) | 51% | 22% |
| `autopricing-14` | -5.0 (-5.5 to -4.5) | 48% | 19% |
| `log-log-ols` | -11.0 (-12.0 to -9.9) | 83% | 17% |
| `ppml` | -13.2 (-14.3 to -12.0) | 79% | 21% |

<!-- results:end -->

## Reproduce

The [raw result](2026-12-online-retail.json) holds the errors of every series. From a clean
checkout of the commit above, the first command downloads 45.6 MB from UCI and checks its hash:

```sh
uv run --no-project --isolated --python 3.14 --with autopricing==0.1.0 --with pyyaml \
  python -m benchmarks.datasets.acquire uci-online-retail-ii
uv run --no-project --isolated --python 3.14 --with autopricing==0.1.0 --with pyyaml \
  python -m benchmarks.online_retail --output benchmark-results/retail.json
```

CPython 3.11 and 3.14 gave the same tables. A separate NumPy program, written from the protocol
without the benchmark code or AutoPricing and with another spreadsheet reader, matched every
cleaned series. It made the same model choice in 11,642 of 11,648 cases, and wherever the choice
agreed, every error matched to within rounding. In the other six cases the two models tie on
validation error, exactly or to 17 digits, so rounding decides.

## Limits

- **One shop.** A UK online gift retailer with many wholesale customers, from 2009 to 2011. Other
  shops may give a different order of methods.
- **The price is not known in advance.** Each test day is predicted from the median price of that
  day's own orders. This is a fair comparison between methods but not a forecast that a user
  could have made the day before.
- **Price and customers are mixed.** Wholesale and retail customers may pay different prices, so
  a day with more wholesale orders can have a lower price and more units. The sensitivity check,
  where bulk discounts count more, gives price a larger advantage (5.0 points), as expected.
- **Days without a sale are missing**, so the errors describe units given at least one sale. A
  series of 112 sale days can span much more than 112 calendar days.
- **The intervals are too narrow**, because events such as Christmas affect many products at
  once. The advantage over average sales had the same sign in all seven quarters.
- **One error measure.** Mean absolute error favors the median by construction. No other measure
  was planned, so none is reported.

## Credit

Chen, D. (2012). Online Retail II [Dataset]. UCI Machine Learning Repository.
[doi.org/10.24432/C5CG6D](https://doi.org/10.24432/C5CG6D). Licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). SciPrice cleaned and aggregated the
data as described above.
