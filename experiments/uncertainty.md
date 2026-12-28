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

## What changed the decision

With both kinds of independent noise, CP-SAT beat unchanged prices in
every draw. Its median advantage over greedy ranged from 0.725% to 0.984%.
At 100 products it still lost to greedy in 6.3% of draws. Budget compliance
was less reliable. At 1,000 products the solver plan exceeded its markdown
budget in 33.3% of joint-noise draws, compared with 17.7% for greedy.

When price sensitivities were reassigned across products, keeping prices
unchanged beat CP-SAT in 96.7% of draws at 100 products and every draw at
the two larger sizes. Even with the same distribution of fractional responses,
the wrong products received price increases or markdowns. A perfectly solved
forecast objective can therefore produce a poor decision.

Keep unchanged prices as a fallback. Validate which products respond to price
and test explicit budget reserves before considering automatic repricing.
Flat response rewards price increases by construction. No stress test here
establishes real price sensitivity or realized profit.

## Reproduce

Run from the repository root on macOS or Linux with Python 3.14 and uv.

```sh
uv run --locked --script experiments/portfolio.py --uncertainty
```

The runner uses OR-Tools 9.15.6755 and NumPy 2.5.5 from the existing
experiment lock. It prints tables to stdout and solver diagnostics to stderr.
The local run used revision dff2def on Apple M4 Pro, macOS 27.2.1 and Python
3.14.6. All nine forecast solves proved optimal, including 10,000 products
in 10.47, 11.94 and 10.64 seconds. Parallel search may choose different tied
plans or reach its time limit. Review status and gap when reproducing.

### Hidden curves and scoring

For a price move of k dollars, weekly demand equals the hidden level minus
k times the hidden slope, floored at zero. The level is demand at the current
price. The slope is the drop in units per dollar. Starting from the scale
forecasts, use NumPy default_rng seeded with [37, product count, catalog seed].

- Common shocks multiply every level by 0.8 or 1.2. Flat response sets all
  slopes to zero. Other parameters stay fixed.
- For each draw, independently multiply each level by a uniform factor from
  0.8 to 1.2 and each slope by one from 0.5 to 1.5. Use the same draws for
  each isolated error and the combined case.
- Shuffle the vector of slopes divided by original levels, multiplying by
  each recipient's original level. Half shuffled averages original and
  reassigned slopes. These cases leave levels unchanged.

Use fractional expected units. Clip orders at item stock, then multiply all
orders by the same fill fraction if they exceed the original fulfillment
limit. Compute contribution as shipped units times new price less unit cost
per unit, and markdown spend as shipped units times positive price reduction.
No extra shortage or overspend penalties apply. Prices already reflect markdowns.
Hand checks cover rationing, stock, zero demand and spend. Six small optimization
checks use enumeration. The forecast control must exactly recover all three
planned contributions and spends with no capacity excess.

### Reading the tables

All entries are percentages. U means unchanged, G greedy and S CP-SAT.
The first three comparisons are medians of paired contribution differences
relative to the second policy. P05 is the fifth percentile of S versus G.
Loss counts how often S underperformed U and G, respectively. Budget is the
frequency of overspend after rationing. Capacity is the frequency of rationing.
Differences within one millionth of a cent count as ties to absorb floating-point
noise. Each of the first four rows summarizes three catalogs, so their percentiles
have little precision. Each remaining row pools 300 paired draws across those
same three catalogs. Draws reuse plans and sizes share catalog prefixes.

### 100 products

| Case | G vs U | S vs U | S vs G | P05 vs G | Loss vs U/G | Budget G/S | Capacity U/G/S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forecast | +3.620 | +4.174 | +1.046 | +0.320 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level -20% | +3.867 | +4.359 | +1.241 | +0.293 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level +20% | +3.318 | +3.908 | +0.484 | +0.372 | 0.0/0.0 | 0.0/0.0 | 100.0/100.0/100.0 |
| Flat response | +2.632 | +2.747 | +0.307 | +0.132 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level noise | +3.648 | +4.198 | +0.921 | +0.188 | 0.0/0.0 | 22.7/27.3 | 9.0/10.0/18.0 |
| Slope noise | +3.423 | +4.136 | +0.820 | -0.035 | 0.0/5.7 | 14.3/24.3 | 0.0/0.0/4.0 |
| Both | +3.438 | +4.147 | +0.725 | -0.018 | 0.0/6.3 | 25.7/30.0 | 9.0/9.7/15.7 |
| Half shuffled | +0.665 | +0.858 | +0.171 | -0.509 | 11.0/37.7 | 20.7/4.7 | 0.0/0.0/0.0 |
| Shuffled | -2.082 | -2.434 | -0.301 | -1.828 | 96.7/65.3 | 26.0/6.7 | 0.0/0.0/0.0 |

### 1,000 products

| Case | G vs U | S vs U | S vs G | P05 vs G | Loss vs U/G | Budget G/S | Capacity U/G/S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forecast | +2.829 | +3.836 | +1.001 | +0.869 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level -20% | +2.878 | +4.138 | +1.213 | +1.044 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level +20% | +2.792 | +3.262 | +0.514 | +0.464 | 0.0/0.0 | 0.0/0.0 | 100.0/100.0/100.0 |
| Flat response | +2.406 | +2.572 | +0.152 | +0.148 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level noise | +2.852 | +3.845 | +0.982 | +0.832 | 0.0/0.0 | 27.7/38.3 | 0.0/0.0/0.0 |
| Slope noise | +2.775 | +3.806 | +0.994 | +0.772 | 0.0/0.0 | 17.7/37.0 | 0.0/0.0/0.0 |
| Both | +2.799 | +3.812 | +0.984 | +0.762 | 0.0/0.0 | 17.7/33.3 | 0.0/0.0/0.0 |
| Half shuffled | -0.273 | +0.232 | +0.511 | +0.245 | 13.3/0.0 | 0.3/0.0 | 0.0/0.0/0.0 |
| Shuffled | -3.384 | -3.373 | +0.014 | -0.432 | 100.0/46.3 | 0.0/0.0 | 0.0/0.0/0.0 |

### 10,000 products

| Case | G vs U | S vs U | S vs G | P05 vs G | Loss vs U/G | Budget G/S | Capacity U/G/S |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Forecast | +2.845 | +3.725 | +0.888 | +0.851 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level -20% | +2.936 | +4.007 | +1.081 | +1.027 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level +20% | +2.832 | +3.296 | +0.428 | +0.416 | 0.0/0.0 | 0.0/0.0 | 100.0/100.0/100.0 |
| Flat response | +2.444 | +2.593 | +0.110 | +0.099 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Level noise | +2.859 | +3.740 | +0.883 | +0.830 | 0.0/0.0 | 5.7/14.3 | 0.0/0.0/0.0 |
| Slope noise | +2.771 | +3.683 | +0.900 | +0.831 | 0.0/0.0 | 0.7/12.7 | 0.0/0.0/0.0 |
| Both | +2.794 | +3.699 | +0.890 | +0.818 | 0.0/0.0 | 0.3/4.0 | 0.0/0.0/0.0 |
| Half shuffled | -0.159 | +0.317 | +0.478 | +0.409 | 0.0/0.0 | 0.0/0.0 | 0.0/0.0/0.0 |
| Shuffled | -3.155 | -3.082 | +0.080 | -0.041 | 100.0/17.0 | 0.0/0.0 | 0.0/0.0/0.0 |

### Repeat check

A second full run also proved all nine forecast optima. All displayed results
matched at 100 and 1,000 products. At 10,000 the repeat gave +0.889%, +0.477%
and +0.079% versus greedy for joint noise, half shuffled and shuffled. The
half-shuffled fifth percentile was +0.408%. Each difference was 0.001
percentage point at displayed precision. All reported event rates matched.
The runner does not impose a tie-break between equally optimal plans.
