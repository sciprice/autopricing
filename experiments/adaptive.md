# Does historical price response help select a pricing policy?

## Protocol fixed before scoring

Use fresh [weekly catalogs](scale.md) with seeds 6, 7 and 8 at 100, 1,000
and 10,000 products. Reuse unchanged, greedy, standard CP-SAT and [risk-aware
CP-SAT](risk.md). Give the fifth policy independent historical evidence for
each forecast. Keep stock, margin, price spacing, change limits and fulfillment
capacity identical. Use the conservative 80% markdown cap for adaptive plans.
Use the same 30-second solve limit and one worker through 1,000 products,
eight at 10,000. Do not tune decisions on simulated outcomes.

The fixed forecasts precede 24 validation weeks starting 2025-01-06 through
2025-06-16. Observe independent uncensored Poisson demand at randomly ordered
prices $1 below and above current, twelve weeks each. Keep 10% of items at
current price throughout as a no-variation control. Estimate units lost per
dollar as half the difference in mean units between low and high prices.
Compare with the forecast slope, dividing absolute disagreement by forecast
units at current price. High confidence means disagreement at most 0.06,
moderate at most 0.14, otherwise low. Always classify constant prices as low.
These illustrative thresholds measure agreement, not calibrated probabilities.

Solve one joint model. High-confidence items use the nominal gain in
contribution, moderate items use the nine-case conservative floor and low
items hold price. Keep only positive moves or unchanged prices. Express both
scores in twentieths of a cent. Recheck all decisions against business rules.

Test accurate, persistently shuffled, flat and mixed response histories.
The mixed population uses equal halves of accurate and unreliable responses,
splitting the latter equally between shuffled and flat in expectation.
Simulate the week starting 2025-06-23 using those responses, plus a sudden
shuffle after accurate history. Apply 100 paired independent level and slope
noise draws per catalog as in [the uncertainty study](uncertainty.md).
Measure mean contribution versus holding, fifth percentile, loss frequencies,
budget and capacity pressure. Examine confidence coverage and verify small
optima. Use a separate random stream for evaluation after freezing plans.
