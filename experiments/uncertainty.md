# Weekly pricing under demand error

## Protocol

Use the [scale benchmark](scale.md) catalogs and policies unchanged. For each
size (100, 1,000 and 10,000 products) and catalog seed (0, 1, 2), freeze the
unchanged, greedy and CP-SAT prices using only the original forecasts. Use
one worker through 1,000 products and eight at 10,000 with the same 30-second
solve limit. Record solver status. Score all policies on the same hidden demand
curves without re-optimization. No historical fitting or temporal split applies.

Check forecast recovery first. Test independent level errors up to 20%,
slope errors up to 50%, both together, common demand shifts of ±20%, and
misassigned price sensitivities. Include a flat response stress test. Use
100 paired draws per stochastic scenario per catalog. Report median weekly
contribution changes against both baselines, downside and loss frequencies.
These are synthetic stress tests, with no estimated probabilities of occurrence.

Limit sales to stock and proportionally ration remaining orders if weekly
fulfillment capacity binds. Treat markdown spend above budget as a breach,
not a reason to discard a draw. Report capacity pressure and overspend
alongside economic outcomes. Validate calculations on hand examples.
