"""Run via portfolio.py --adaptive using the experiment lock."""

import sys
from collections import defaultdict
from itertools import combinations, product

import numpy as np
from risk import conservative, floor_score, verify_risk
from scale import STEPS, benchmark, catalog, evaluate, options, solve_grid, verify_small
from uncertainty import check_ledger, outcomes

LOW, MEDIUM, HIGH = range(3)


def histories(inputs, seed):
    n = len(inputs)
    q, slope = inputs[:, 2], inputs[:, 3]
    rng = np.random.default_rng([39, n, seed])
    shuffled = q * rng.permutation(slope / q)
    mix = rng.random(n)
    curves = {
        "Accurate": slope,
        "Shuffled": shuffled,
        "Flat": np.zeros(n),
        "Mixed": np.where(mix < 0.5, slope, np.where(mix < 0.75, shuffled, 0)),
    }
    shifts = rng.permuted(np.tile([-1, 1] * 12, (n, 1)), axis=1)
    shifts[rng.choice(n, n // 10, replace=False)] = 0
    observed = {
        name: rng.poisson(q[:, None] - shifts * curve[:, None]) for name, curve in curves.items()
    }
    return shifts, observed, curves


def confidence(inputs, shifts, counts):
    # On the balanced design, slope = (sum at low - sum at high) / 24.
    # Compare using integers so exact threshold ties are reproducible.
    q, slope = inputs[:, 2], inputs[:, 3]
    error = 100 * np.abs(-(shifts * counts).sum(axis=1) - 24 * slope)
    tiers = np.where(error <= 6 * 24 * q, HIGH, np.where(error <= 14 * 24 * q, MEDIUM, LOW))
    tiers[np.ptp(shifts, axis=1) == 0] = LOW
    return tiers


def adaptive(rows, tiers, workers):
    n = len(rows)
    grid = []
    for row, tier, choices in zip(rows, tiers, options(rows), strict=True):
        allowed = {0: (0, 0, 0)}
        for k, (v, delta, spend) in choices.items():
            if k == 0 or tier == LOW:
                continue
            score = 20 * (v - choices[0][0]) if tier == HIGH else floor_score(row, k)
            if score > 0:
                allowed[k] = (score, delta, spend)
        grid.append(allowed)
    slack = sum(row[2] for row in rows) // 100
    result, plan = solve_grid(grid, slack, [0] * n, 160 * n, workers)
    if plan is None:
        raise RuntimeError(result)
    ledger = evaluate(rows, plan)
    if not ledger or ledger["markdown_cents"] > 160 * n:
        raise ValueError("Invalid adaptive plan")
    for row, tier, k in zip(rows, tiers, plan, strict=True):
        if k and (tier == LOW or (tier == MEDIUM and floor_score(row, k) <= 0)):
            raise ValueError("Invalid confidence decision")
    return result, plan, ledger


def verify_adaptive():
    inputs = np.array([[999, 499, 50, 10, 100]] * 5)
    shifts = np.tile([-1, 1] * 12, (5, 1))
    shifts[-1] = 0
    counts = 50 - shifts * np.array([10, 7, 3, 2, 10])[:, None]
    np.testing.assert_array_equal(
        confidence(inputs, shifts, counts), [HIGH, HIGH, MEDIUM, LOW, LOW]
    )
    for seed in range(3):
        rows = catalog(10, seed)
        tiers = [HIGH, LOW, MEDIUM] * 3 + [HIGH]
        best = 0
        for i, j in combinations(range(10), 2):
            plan = [0] * 10
            for plan[i], plan[j] in product(STEPS, repeat=2):
                checked = evaluate(rows, plan)
                if not checked or checked["markdown_cents"] > 1600:
                    continue
                total = 0
                for idx in (i, j):
                    k = plan[idx]
                    if not k:
                        continue
                    p, c, q, s, _ = rows[idx]
                    gain = 20 * ((p + 100 * k - c) * (q - k * s) - (p - c) * q)
                    if tiers[idx] == MEDIUM:
                        gain = floor_score(rows[idx], k)
                    if tiers[idx] == LOW or gain <= 0:
                        break
                    total += gain
                else:
                    best = max(best, total)
        result, _, _ = adaptive(rows, tiers, 1)
        if result["status"] != "OPTIMAL" or result["objective"] != best:
            raise ValueError((result, best))


def diagnostic(n, seed, name, result):
    print(
        n,
        seed,
        name,
        result["status"],
        result.get("gap"),
        result["solve_s"],
        file=sys.stderr,
        flush=True,
    )


def freeze(rows, shifts, observed, seed):
    n = len(rows)
    workers = 8 if n == 10000 else 1
    standard = benchmark(rows, workers, include_steps=True)
    diagnostic(n, seed, "Standard", standard)
    risk, conservative_steps, ledger = conservative(rows, workers)
    diagnostic(n, seed, "Risk", risk)
    inputs = np.array(rows)
    plans = {}
    coverage = {}
    for name, counts in observed.items():
        tiers = confidence(inputs, shifts, counts)
        result, steps, checked = adaptive(rows, tiers, workers)
        diagnostic(n, seed, name, result)
        policies = np.array([*standard["steps"], conservative_steps, steps])
        ledgers = [standard["current"], standard["greedy"], standard["plan"], ledger, checked]
        np.testing.assert_array_equal(
            outcomes(inputs, policies, inputs[:, 2], inputs[:, 3]),
            [[x["cents"], x["markdown_cents"], 0] for x in ledgers],
        )
        plans[name] = policies
        coverage[name] = [*(np.bincount(tiers, minlength=3) / n), checked["changes"] / n]
    return plans, coverage


def score(inputs, seed, plans, curves, grouped):
    n = len(inputs)
    rng = np.random.default_rng([40, n, seed])
    sudden = inputs[:, 2] * rng.permutation(inputs[:, 3] / inputs[:, 2])
    for _ in range(100):
        level = inputs[:, 2] * rng.uniform(0.8, 1.2, n)
        noise = rng.uniform(0.5, 1.5, n)
        for case, curve in curves.items():
            grouped[case].append(outcomes(inputs, plans[case], level, curve * noise))
        # Same future as Shuffled but no warning in the validation weeks.
        matched = outcomes(inputs, plans["Accurate"], level, curves["Shuffled"] * noise)
        np.testing.assert_array_equal(matched[:4], grouped["Shuffled"][-1][:4])
        grouped["No warning"].append(matched)
        grouped["Sudden"].append(outcomes(inputs, plans["Accurate"], level, sudden * noise))


def report(n, grouped, coverage):
    print(f"\n### {n:,} products\n")
    print("| History | Low | Moderate | High | Changed |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for name, shares in coverage.items():
        print("|", name, "|", " | ".join(f"{x:.2f}" for x in np.mean(shares, axis=0) * 100), "|")
    print("\n| Case | Policy | Mean | P05 | Loss | Budget | Rationing |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: |")
    for case, draws in grouped.items():
        data = np.stack(draws)
        baseline = data[:, 0, 0]
        for i, label in enumerate(("Hold", "Greedy", "Standard", "Risk", "Adaptive")):
            value, spend, limited = data[:, i, :].T
            gain = value / baseline - 1
            metrics = [
                gain.mean(),
                np.percentile(gain, 5),
                (value < baseline - 1e-6).mean(),
                (spend > 200 * n + 1e-6).mean(),
                limited.mean(),
            ]
            print(
                "|",
                case,
                "|",
                label,
                "|",
                " | ".join(f"{100 * x:.2f}" for x in metrics),
                "|",
                flush=True,
            )


def run():
    verify_small()
    check_ledger()
    verify_risk()
    verify_adaptive()
    for n in (100, 1000, 10000):
        grouped, coverage = defaultdict(list), defaultdict(list)
        for seed in (6, 7, 8):
            rows = catalog(n, seed)
            inputs = np.array(rows)
            shifts, observed, curves = histories(inputs, seed)
            plans, shares = freeze(rows, shifts, observed, seed)
            for name, share in shares.items():
                coverage[name].append(share)
            score(inputs, seed, plans, curves, grouped)
        report(n, grouped, coverage)
