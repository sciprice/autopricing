"""Run through portfolio.py --risk in the isolated OR-Tools environment."""

import sys
from collections import defaultdict
from fractions import Fraction
from itertools import combinations, product

import numpy as np
from scale import STEPS, benchmark, catalog, evaluate, options, solve_grid, verify_small
from uncertainty import check_ledger, outcomes, scenarios


def floor_score(row, step):
    # Twentieths of a unit represent fifths, halves and quarters exactly.
    p, c, q, slope, stock = row
    margin = p - c
    return min(
        (margin + 100 * step) * min(20 * stock, max(0, level - response * step))
        - margin * min(level, 20 * stock)
        for level in (16 * q, 20 * q, 24 * q)
        for response in (10 * slope, 30 * slope, 5 * q)
    )


def conservative(rows, workers):
    n = len(rows)
    grid = []
    for row, choices in zip(rows, options(rows), strict=True):
        allowed = {}
        for k, (_, delta, spend) in choices.items():
            score = floor_score(row, k)
            if not k or score > 0:
                allowed[k] = (score, delta, spend)
        grid.append(allowed)
    slack = sum(row[2] for row in rows) // 100
    result, plan = solve_grid(grid, slack, [0] * n, 160 * n, workers)
    if plan is None:
        raise RuntimeError(result)
    checked = evaluate(rows, plan)
    if not checked or checked["markdown_cents"] > 160 * n:
        raise ValueError("Invalid reserved plan")
    return result, plan, checked


def verify_risk():
    # A profitable one-dollar markdown uses all four units of spare capacity.
    fixture = [(2999, 1400, 10, 4, 20), (3199, 1500, 50, 1, 50)]
    fixture += [(1999, 1000, 50, 1, 50), (2199, 1100, 50, 1, 50)] * 4
    for rows in [fixture, *(catalog(10, seed) for seed in range(3))]:
        scores = {}
        for i, (p, c, q, slope, stock) in enumerate(rows):
            for k in STEPS:
                gains = []
                for scale in (4, 5, 6):
                    base = Fraction(scale * q, 5)
                    for rate in (Fraction(slope, 2), Fraction(3 * slope, 2), Fraction(q, 4)):
                        sold = max(0, min(stock, base - k * rate))
                        gains.append((sold - min(stock, base)) * (p - c) + sold * 100 * k)
                scores[i, k] = min(gains) * 20
                if scores[i, k] != floor_score(rows[i], k):
                    raise ValueError("Stress score mismatch")
        best = 0
        for i, j in combinations(range(10), 2):
            steps = [0] * 10
            for steps[i], steps[j] in product(STEPS, repeat=2):
                if any(steps[t] and scores[t, steps[t]] <= 0 for t in (i, j)):
                    continue
                check = evaluate(rows, steps)
                if check and check["markdown_cents"] <= 1600:
                    best = max(best, scores[i, steps[i]] + scores[j, steps[j]])
        result, plan, _ = conservative(rows, 1)
        if rows is fixture and plan != [-1] + [0] * 9:
            raise ValueError("Expected exactly one markdown")
        if result["status"] != "OPTIMAL" or best != result["objective"]:
            raise ValueError((best, result))


def report(n, grouped):
    print(f"\n### {n:,} products\n")
    print("| Case | Mean G/S/R | P05 G/S/R | Loss G/S/R | R vs G/S | Budget G/S/R | Cap U/G/S/R |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")

    def fmt(values):
        return " / ".join(f"{x * 100:.2f}" for x in values)

    for name, draws in grouped.items():
        data = np.stack(draws)
        totals = data[:, :, 0]
        gains = totals[:, 1:] / totals[:, :1] - 1
        metrics = [
            gains.mean(axis=0),
            np.percentile(gains, 5, axis=0),
            (totals[:, 1:] < totals[:, :1] - 1e-6).mean(axis=0),
            (totals[:, 3:] / totals[:, 1:3] - 1).mean(axis=0),
            (data[:, 1:, 1] > 200 * n + 1e-6).mean(axis=0),
            data[:, :, 2].mean(axis=0),
        ]
        print("|", name, "|", " | ".join(map(fmt, metrics)), "|", flush=True)


def run():
    verify_small()
    check_ledger()
    verify_risk()
    for n in (100, 1000, 10000):
        grouped = defaultdict(list)
        workers = 8 if n == 10000 else 1
        for seed in (3, 4, 5):
            rows = catalog(n, seed)
            std = benchmark(rows, workers, include_steps=True)
            if "steps" not in std:
                raise RuntimeError(std)
            risk, plan, ledger = conservative(rows, workers)
            print(
                n,
                seed,
                std["status"],
                std["gap"],
                std["solve_s"],
                risk["status"],
                risk["gap"],
                risk["solve_s"],
                ledger,
                file=sys.stderr,
                flush=True,
            )
            steps = np.array([*std["steps"], plan])
            inputs = np.array(rows)
            for case, level, slope in scenarios(inputs, seed):
                scored = outcomes(inputs, steps, level, slope)
                if case == "Forecast":
                    checks = [std["current"], std["greedy"], std["plan"], ledger]
                    expected = [[v["cents"], v["markdown_cents"], 0] for v in checks]
                    np.testing.assert_array_equal(scored, expected)
                grouped[case].append(scored)
        report(n, grouped)
