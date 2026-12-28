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

Compare the installed API's mean/linear selection, repository log-log OLS
and Poisson PML benchmarks, scikit-learn unpenalized Poisson regression,
statsmodels Poisson GLM and a SciPy censored Poisson likelihood. The last
method alone uses the known stock cap. Compare predicted demand to the
true expected units and uncapped realized counts on the final block.
Measure signed and absolute elasticity error at $10, sign errors, empirical
95% interval coverage and width. Include failures and uncertainty limitations.
Use stratified resampling for selection and log-log OLS, and model-based
and sandwich standard errors for likelihood fits. No tuning on holdout data.
