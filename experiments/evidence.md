# Evidence-aware monitoring under stockouts

## Protocol fixed before scoring

Repeat the [hierarchy experiment](hierarchy.md) on fresh catalogs with
seeds 15–17 at 100, 1,000 and 10,000 products. Keep the eight prior policies,
weekly panel cost, 16 weeks starting 2025-06-23, business rules, nine cases
and 30 holdout paths per catalog. Add three variants of the hierarchy.

- Corrected only keeps the prior thresholds. For recorded sales at the
  stock cap, replace that arm's count by the conditional Poisson mean given
  sales at least as large as the cap, using the pre-existing forecast for
  that price and exposure. Missing records stay missing.
- Calibrated only keeps the prior complete-pair observations. Require at
  least 24 usable item-weeks globally, 12 per category and two per product.
  Pool at most four completed weeks. Require a catalog or category slope
  loss above 0.40 or an absolute item error above 0.20 and a standardized
  score above the calibrated threshold. Keep the prior two-calm recovery.
- Evidence combines correction with the same evidence gates and separately
  calibrated thresholds. No rule sees uncensored counts or evaluation labels.

Target at most 5% of 16-week control paths with any alarm. Allocate 2% to
catalog, 2% to category and 1% to item screens. Calibrate each size on
separate stable and volume-surge simulations, 50 paths per control per
catalog. Use the stricter of the two empirical upper cutoffs per family
over path maxima across all eligible looks and members. Freeze thresholds
before scoring. Report held-out alarm rates, missed changes, response
error, net contribution, downside, budget and targeting. No retuning.
