# Demand estimation under stockouts

## Protocol fixed before scoring

Use 200 synthetic histories (seeds 1000–1199) per case. Randomize the order
of $8, $9, $10, $11 and $12 within each five-day block. Each day has full
exposure. Train on 2025-01-01 through 03-21 (80 days), validate through
04-10 (20 days) and reserve 04-11 through 04-30 (20 days) for scoring.
Only the package selects a model by validation MAE. All final fits use the
same first 100 days. No estimator sees latent sales or future outcomes.

Generate daily Poisson demand with mean 20 times (price / 10) raised to
−1.5. Reuse identical latent paths with no cap, 23 units or 16 units of
daily stock. Test additional cases with 23 units of stock and independent
gamma demand multipliers (shape 5, mean 1), low demand (mean 1 at $10,
cap 2), and a flat response (mean 20, cap 23). Observations are sales,
the lesser of demand and stock. A sale at the cap means demand was at
least that high. No replenishment within a day.

Compare the public API's mean/linear selection, repository log-log OLS
and Poisson PML benchmarks, scikit-learn unpenalized Poisson regression,
statsmodels Poisson GLM and a SciPy censored Poisson likelihood. The last
method alone uses the known stock cap. Compare predicted demand to the
true expected units and uncapped realized counts on the final block.
Measure signed and absolute elasticity error at $10, sign errors, empirical
95% interval coverage and width. Include failures and uncertainty limitations.
Use stratified resampling for selection and log-log OLS, and model-based
and sandwich standard errors for likelihood fits. No tuning on holdout data.

## Decision

Keep scikit-learn and statsmodels as independent numerical checks. The
repository's Poisson pseudo-maximum likelihood (PPML) recovered the same
slopes and expected units to numerical tolerance on the same sales. These
three fits all mistake censored sales for demand. Changing libraries alone
does not solve that problem.

Evaluate the censored likelihood further where daily availability is known.
With a 16-unit cap, 78.17% of history reached the limit. Average fitted
elasticity was −0.279 for the package, −0.307 for ordinary PPML and −1.556
for the censored fit, against truth −1.5. The latter reduced mean-demand
error from 5.506 to 1.250 units per day relative to the package. Its standard
interval covered truth in 95.5% of histories versus zero for the other
methods. The censoring model gets both the correct count family and extra
information about inventory. This is a test of modeling assumptions, not
a general library ranking.

Important exceptions:

- When demand was overdispersed, the censored model's 95% intervals covered
  truth only 36.5% of the time. Sandwich errors raised that to 65.5%. Changing
  the variance estimate cannot remove the +0.438 elasticity bias. Compare
  a censored negative binomial likelihood with estimated dispersion on fresh
  histories before relying on interval coverage.
- At low volume the censored model had the lowest mean-demand error but
  higher elasticity error than ordinary PPML (0.612 versus 0.497). Its
  average interval width was 2.917. The package had the lowest absolute
  error on realized counts. It selected the mean in half the histories.
- Flat demand favored the package for elasticity error. Its selected mean
  has zero fitted response by construction. Selection of that model alone
  cannot establish that a real customer population is insensitive to price.

The [earlier stockout experiment](evidence.md) imputed counts from an existing
forecast. Here the censored fit estimates the whole curve directly from
sales and known caps. These studies have different targets and data. No
assumption of randomized prices, exact exposure or known stock is verified
for real transactions. No real profit or causal effect is established.

## Reproduce

Run from the repository root with uv and Python 3.13.

```sh
uv run --locked --script experiments/estimators.py
```

The script uses its own lock and imports the public package from src and the
three adapters from benchmarks/methods.py. It runs separately from ordinary
CI. No project or prior experiment lock changes. The local environment was
Apple M4 Pro, CPython 3.13.9, NumPy 2.5.5, SciPy 1.18.1, scikit-learn 1.10.0
and statsmodels 0.15.0. Four worker processes each limit numerical libraries
to one thread. No speed comparisons are intended.

## Methods and checks

NumPy default_rng uses [43, seed] for data. The price grid is balanced within
each time block. The forecast target is the marginal expected daily demand
at the held-out prices. For the gamma mixture, integrate over the unobserved
daily multiplier. Count error uses the actual synthetic uncapped counts.
The scores are correlated across cases because the generator reuses seeds.
There are 1,200 case histories, not 1,200 independent demand processes.

AutoPricing uses the existing history-only adapter, which reserves a
synthetic last day to keep the scoring block out of selection. Compute
point elasticity as slope times price divided by expected units at $10.
The centered $9–$11 difference is exact for these fitted affine curves.
Undefined values are rejected. Log-log OLS uses the repository's smearing
correction and omits zero sales. The Poisson fits retain zeros and regress
log expected units on an intercept and log(price / 10). Their slope is
elasticity. Scikit-learn uses alpha zero and Newton-Cholesky. Statsmodels
uses a Poisson GLM. Neither includes a censoring indicator.

The SciPy implementation contributes the Poisson log probability for an
uncapped count. At the cap c it contributes log P(Y ≥ c). The derivative
with respect to log mean is r = c P(Y = c) / P(Y ≥ c), and observed
information is r times (mean + r − c). No latent counts enter fitting.
The first bounded L-BFGS-B run rejected 39 fits across the six cases
(6, 10, 8, 7, 2 and 6 in table order). We added a numerical retry solving
both score equations with bounded least squares. It preserves the objective
and checks positive curvature, finite residuals and interior solutions.
The original and retry require the maximum absolute average score to be
at most 0.000001. Reject solutions near the log-mean bounds ±8 or slope
bounds ±15. No rejected observations are replaced by ground truth.

Checks include known linear elasticity, unchanged projections under extreme
future perturbations, rejection of constant-price, all-zero and fully
censored histories by the experimental estimator, and finite differences
of the likelihood and score. Central differences use step 0.00001 and
relative and absolute tolerances 1e-7 and 1e-8 for truncation and rounding.
Predictions and elasticities for equivalent fits must agree within relative
1e-6 plus absolute 1e-7 to allow different stopping rules near zero.
The SciPy comparison in this parity check applies only to the Open case.

## Reading the tables

- Fits counts successful histories out of 200. Mean MAE and Count MAE
  are mean absolute errors in units per day. Bias is estimated elasticity
  minus true elasticity. Sign % counts nonnegative estimates when truth
  is negative. The flat case has no directional target.
- CI n counts valid elasticity intervals. Cover % is the share containing
  truth. Width is the mean upper minus lower endpoint in elasticity units.
  The intervals quantify parameter uncertainty, not future sales variation.
  At 200 independent seeds, coverage near 95% has Monte Carlo standard
  error around 1.5 percentage points.
- For the package and log-log OLS use 99 percentile bootstrap resamples
  per history, seeded [44, seed] and stratified by price and train versus
  validation. Repeat model selection on every resample. Require every
  resample to succeed. These exploratory intervals have coarse tails and
  assume independent days. They are not public package outputs.
- For likelihood fits use 95% normal intervals based on inverse observed
  information. HC0 uses the unadjusted sandwich covariance from individual
  daily scores. The harness constructs both intervals for comparability
  and checks the default GLM endpoints against statsmodels. These columns
  do not imply native uncertainty APIs in all libraries.

## Local evidence

Two full runs with the retry at runner revision 5a90212 produced identical
tables. All 39 retries passed in each run. All 7,200 primary fits and
elasticity intervals per run were available. Equivalent Poisson fits passed
2,600 matched checks, including 2,400 comparisons with scikit-learn and
statsmodels across all six cases. The first pass and numerical fix used
the same synthetic histories. The repeat checks reproducibility, not
generalization to new data.

### Open

Cap hits 0.00%, zeros 0.00%, mean selected 6 times.

| Method | Fits | Mean MAE | Count MAE | Bias | Elasticity MAE | Sign % | CI n | Cover % | Width | HC0 % | HC0 width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AutoPricing | 200 | 0.884 | 3.722 | +0.016 | 0.180 | 3.0 | 200 | 88.0 | 0.948 | — | — |
| Log-log OLS | 200 | 0.578 | 3.665 | -0.045 | 0.152 | 0.0 | 200 | 87.0 | 0.575 | — | — |
| Repo PPML | 200 | 0.543 | 3.661 | -0.007 | 0.139 | 0.0 | 200 | 92.0 | 0.599 | 92.0 | 0.591 |
| scikit-learn | 200 | 0.543 | 3.661 | -0.007 | 0.139 | 0.0 | 200 | 92.0 | 0.599 | 92.0 | 0.591 |
| statsmodels | 200 | 0.543 | 3.661 | -0.007 | 0.139 | 0.0 | 200 | 92.0 | 0.599 | 92.0 | 0.591 |
| SciPy censored | 200 | 0.543 | 3.661 | -0.007 | 0.139 | 0.0 | 200 | 92.0 | 0.599 | 92.0 | 0.591 |

Largest absolute slope difference across 600 matched Poisson comparisons was 2.54e-08.

### Cap 23

Cap hits 36.92%, zeros 0.00%, mean selected 2 times.

| Method | Fits | Mean MAE | Count MAE | Bias | Elasticity MAE | Sign % | CI n | Cover % | Width | HC0 % | HC0 width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AutoPricing | 200 | 1.900 | 4.034 | +0.518 | 0.518 | 1.0 | 200 | 1.0 | 0.572 | — | — |
| Log-log OLS | 200 | 1.832 | 3.946 | +0.435 | 0.435 | 0.0 | 200 | 10.0 | 0.463 | — | — |
| Repo PPML | 200 | 1.964 | 4.020 | +0.534 | 0.534 | 0.0 | 200 | 4.0 | 0.624 | 0.5 | 0.440 |
| scikit-learn | 200 | 1.964 | 4.020 | +0.534 | 0.534 | 0.0 | 200 | 4.0 | 0.624 | 0.5 | 0.440 |
| statsmodels | 200 | 1.964 | 4.020 | +0.534 | 0.534 | 0.0 | 200 | 4.0 | 0.624 | 0.5 | 0.440 |
| SciPy censored | 200 | 0.632 | 3.675 | -0.015 | 0.169 | 0.0 | 200 | 91.5 | 0.739 | 92.0 | 0.731 |

Largest absolute slope difference across 400 matched Poisson comparisons was 5.11e-15.

### Cap 16

Cap hits 78.17%, zeros 0.00%, mean selected 28 times.

| Method | Fits | Mean MAE | Count MAE | Bias | Elasticity MAE | Sign % | CI n | Cover % | Width | HC0 % | HC0 width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AutoPricing | 200 | 5.506 | 6.286 | +1.221 | 1.221 | 14.0 | 200 | 0.0 | 0.389 | — | — |
| Log-log OLS | 200 | 5.493 | 6.232 | +1.145 | 1.145 | 0.0 | 200 | 0.0 | 0.317 | — | — |
| Repo PPML | 200 | 5.499 | 6.267 | +1.193 | 1.193 | 0.0 | 200 | 0.0 | 0.698 | 0.0 | 0.292 |
| scikit-learn | 200 | 5.499 | 6.267 | +1.193 | 1.193 | 0.0 | 200 | 0.0 | 0.698 | 0.0 | 0.292 |
| statsmodels | 200 | 5.499 | 6.267 | +1.193 | 1.193 | 0.0 | 200 | 0.0 | 0.698 | 0.0 | 0.292 |
| SciPy censored | 200 | 1.250 | 3.878 | -0.056 | 0.300 | 0.0 | 200 | 95.5 | 1.421 | 94.0 | 1.291 |

Largest absolute slope difference across 400 matched Poisson comparisons was 1.32e-11.

### Overdispersed

Cap hits 36.70%, zeros 0.05%, mean selected 29 times.

| Method | Fits | Mean MAE | Count MAE | Bias | Elasticity MAE | Sign % | CI n | Cover % | Width | HC0 % | HC0 width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AutoPricing | 200 | 3.768 | 8.603 | +0.740 | 0.740 | 14.5 | 200 | 18.5 | 1.133 | — | — |
| Log-log OLS | 200 | 3.575 | 8.455 | +0.457 | 0.465 | 0.0 | 200 | 59.5 | 1.080 | — | — |
| Repo PPML | 200 | 3.676 | 8.527 | +0.651 | 0.651 | 0.0 | 200 | 7.5 | 0.658 | 17.5 | 0.873 |
| scikit-learn | 200 | 3.676 | 8.527 | +0.651 | 0.651 | 0.0 | 200 | 7.5 | 0.658 | 17.5 | 0.873 |
| statsmodels | 200 | 3.676 | 8.527 | +0.651 | 0.651 | 0.0 | 200 | 7.5 | 0.658 | 17.5 | 0.873 |
| SciPy censored | 200 | 2.800 | 8.338 | +0.438 | 0.447 | 0.0 | 200 | 36.5 | 0.695 | 65.5 | 1.089 |

Largest absolute slope difference across 400 matched Poisson comparisons was 1.53e-11.

### Low

Cap hits 27.92%, zeros 36.49%, mean selected 100 times.

| Method | Fits | Mean MAE | Count MAE | Bias | Elasticity MAE | Sign % | CI n | Cover % | Width | HC0 % | HC0 width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AutoPricing | 200 | 0.177 | 0.779 | +0.725 | 0.974 | 50.0 | 200 | 82.0 | 2.195 | — | — |
| Log-log OLS | 200 | 0.391 | 0.925 | +1.100 | 1.100 | 11.0 | 200 | 1.5 | 1.065 | — | — |
| Repo PPML | 200 | 0.143 | 0.784 | +0.182 | 0.497 | 2.5 | 200 | 98.0 | 2.868 | 93.5 | 2.310 |
| scikit-learn | 200 | 0.143 | 0.784 | +0.182 | 0.497 | 2.5 | 200 | 98.0 | 2.868 | 93.5 | 2.310 |
| statsmodels | 200 | 0.143 | 0.784 | +0.182 | 0.497 | 2.5 | 200 | 98.0 | 2.868 | 93.5 | 2.310 |
| SciPy censored | 200 | 0.123 | 0.802 | -0.148 | 0.612 | 2.5 | 200 | 95.5 | 2.917 | 95.5 | 2.893 |

Largest absolute slope difference across 400 matched Poisson comparisons was 2.86e-10.

### Flat

Cap hits 28.15%, zeros 0.00%, mean selected 106 times.

| Method | Fits | Mean MAE | Count MAE | Bias | Elasticity MAE | Sign % | CI n | Cover % | Width | HC0 % | HC0 width |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AutoPricing | 200 | 0.731 | 3.558 | +0.002 | 0.065 | — | 200 | 100.0 | 0.360 | — | — |
| Log-log OLS | 200 | 0.741 | 3.562 | +0.001 | 0.106 | — | 200 | 93.0 | 0.490 | — | — |
| Repo PPML | 200 | 0.734 | 3.559 | +0.001 | 0.098 | — | 200 | 100.0 | 0.623 | 95.0 | 0.483 |
| scikit-learn | 200 | 0.734 | 3.559 | +0.001 | 0.098 | — | 200 | 100.0 | 0.623 | 95.0 | 0.483 |
| statsmodels | 200 | 0.734 | 3.559 | +0.001 | 0.098 | — | 200 | 100.0 | 0.623 | 95.0 | 0.483 |
| SciPy censored | 200 | 0.529 | 3.571 | +0.000 | 0.133 | — | 200 | 94.5 | 0.641 | 94.5 | 0.638 |

Largest absolute slope difference across 400 matched Poisson comparisons was 6.91e-12.
