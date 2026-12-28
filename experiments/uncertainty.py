"""Paired stress tests for frozen prices. Run via portfolio.py --uncertainty."""

import sys
from collections import defaultdict

import numpy as np
from scale import benchmark, catalog, verify_small


def outcomes(rows, steps, level, slope):
    """One week. Vectors have one entry per SKU, steps one row per policy."""
    price, cost, forecast, _, stock = rows.T
    demand = np.maximum(0, level - steps * slope)
    orders = np.minimum(stock, demand)
    volume = orders.sum(axis=1)
    capacity = forecast.sum() * 101 // 100
    fill = capacity / np.maximum(capacity, volume)
    contribution = ((price + 100 * steps - cost) * orders).sum(axis=1) * fill
    spend = (np.maximum(0, -100 * steps) * orders).sum(axis=1) * fill
    return np.column_stack((contribution, spend, volume > capacity))


def scenarios(rows, seed):
    n = len(rows)
    rng = np.random.default_rng([37, n, seed])
    q, slope = rows[:, 2], rows[:, 3]
    yield "Forecast", q, slope
    yield "Level -20%", q * 0.8, slope
    yield "Level +20%", q * 1.2, slope
    yield "Flat response", q, np.zeros(n)
    for _ in range(100):
        level = q * rng.uniform(0.8, 1.2, n)
        response = slope * rng.uniform(0.5, 1.5, n)
        # Shuffle fractional response to preserve the distribution across SKUs.
        shuffled = q * rng.permutation(slope / q)
        yield "Level noise", level, slope
        yield "Slope noise", q, response
        yield "Both", level, response
        yield "Half shuffled", q, (slope + shuffled) / 2
        yield "Shuffled", q, shuffled


def check_ledger():
    # Capacity 10. Orders 8 and 4 after stock limits, so ship 5/6 of each.
    rows = np.array([[999, 499, 5, 1, 8], [1199, 699, 5, 1, 6]])
    out = outcomes(rows, np.array([[-1, 1], [0, 0]]), np.array([9, 5]), np.ones(2))
    np.testing.assert_allclose(
        out, [[5600 * 5 / 6, 800 * 5 / 6, 1], [5000, 0, 1]], rtol=0, atol=1e-8
    )
    out = outcomes(rows, np.array([[2, 0]]), np.array([1, 5]), np.ones(2))
    np.testing.assert_array_equal(out, [[2500, 0, 0]])


def report(n, results):
    print(f"\n### {n:,} products\n")
    print(
        "| Case | G vs U | S vs U | S vs G | P05 vs G | Loss vs U/G | Budget G/S | Capacity U/G/S |"
    )
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")

    def rates(events):
        return "/".join(f"{x:.1f}" for x in 100 * events.mean(axis=0))

    for name, draws in results.items():
        data = np.stack(draws)
        u, g, s = data[:, :, 0].T
        delta = (s / g - 1) * 100
        gains = [
            np.median((g / u - 1) * 100),
            np.median((s / u - 1) * 100),
            np.median(delta),
            np.percentile(delta, 5),
        ]
        losses = rates(np.column_stack((s < u - 1e-6, s < g - 1e-6)))
        budget = rates(data[:, 1:, 1] > 200 * n + 1e-6)
        capacity = rates(data[:, :, 2])
        values = " | ".join(f"{v:+.3f}" for v in gains)
        print(f"| {name} | {values} | {losses} | {budget} | {capacity} |", flush=True)


def run():
    check_ledger()
    verify_small()
    for n in (100, 1000, 10000):
        results = defaultdict(list)
        for seed in range(3):
            rows = catalog(n, seed)
            result = benchmark(rows, workers=8 if n == 10000 else 1, include_steps=True)
            print(
                n,
                seed,
                result["status"],
                result["solve_s"],
                result.get("gap"),
                file=sys.stderr,
                flush=True,
            )
            if "steps" not in result:
                raise RuntimeError(result["status"])
            steps = np.array(result["steps"])
            inputs = np.array(rows)
            for name, level, slope in scenarios(inputs, seed):
                scored = outcomes(inputs, steps, level, slope)
                if name == "Forecast":
                    expected = [
                        [result[k]["cents"], result[k]["markdown_cents"], 0]
                        for k in ("current", "greedy", "plan")
                    ]
                    np.testing.assert_array_equal(scored, expected)
                results[name].append(scored)
        report(n, results)
