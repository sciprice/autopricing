"""Synthetic weekly catalogs. Use the locked portfolio.py --scale entry point."""

import json
import platform
import resource
import subprocess
import sys
from itertools import combinations, product
from random import Random
from time import perf_counter

import ortools
from ortools.sat.python import cp_model

STEPS = range(-2, 3)


def catalog(n, seed):
    rng = Random(seed)
    rows = []
    for i in range(n):
        if i % 2 == 0:
            standard = 100 * rng.randint(10, 30) - 1
        price = standard + 200 * (i % 2)
        cost = price * rng.randint(45, 74) // 100
        units = rng.randint(10, 50)
        slope = rng.randint(1, units // 2)
        stock = units + rng.randint(0, units)
        rows.append((price, cost, units, slope, stock))
    return rows


def evaluate(rows, plan):
    """Independent ledger. Return None if any policy fails."""
    value = volume = spend = changes = baseline = 0
    regular = 0
    for i, ((p, c, q, slope, stock), step) in enumerate(zip(rows, plan, strict=True)):
        price = p + 100 * step
        units = q - slope * step
        if step not in STEPS or 4 * (price - c) < price or not 0 <= units <= stock:
            return None
        if i % 2 and price < regular + 100:
            return None
        regular = price
        value += (price - c) * units
        volume += units
        spend += max(0, p - price) * units
        changes += step != 0
        baseline += q
    if 5 * changes > len(rows) or spend > 200 * len(rows) or volume * 100 > 101 * baseline:
        return None
    return dict(cents=value, units=volume, markdown_cents=spend, changes=changes)


def options(rows):
    for p, c, q, slope, stock in rows:
        row = {}
        for k in STEPS:
            price, units = p + 100 * k, q - slope * k
            if units <= stock and 3 * price >= 4 * c:
                row[k] = ((price - c) * units, units - q, max(0, -100 * k) * units)
        yield row


def greedy(grid, slack):
    moves = [
        (v - row[0][0], i, k)
        for i, row in enumerate(grid)
        for k, (v, _, _) in row.items()
        if v > row[0][0]
    ]
    plan = [0] * len(grid)
    budget = 200 * len(grid)
    left = len(grid) // 5
    for _, i, k in sorted(moves, reverse=True):
        if not left:
            break
        _, delta, spend = grid[i][k]
        if plan[i] or spend > budget or delta > slack:
            continue
        if (k - plan[i ^ 1]) * (1 if i % 2 == 0 else -1) > 1:
            continue
        plan[i] = k
        budget -= spend
        slack -= delta
        left -= 1
    return plan


def benchmark(rows, workers=1, *, include_steps=False):
    n = len(rows)
    current = evaluate(rows, [0] * n)
    start = perf_counter()
    grid = list(options(rows))
    slack = current["units"] // 100
    hint = greedy(grid, slack)
    baseline = evaluate(rows, hint)
    if not baseline or baseline["cents"] < current["cents"]:
        raise ValueError("Invalid greedy plan")
    elapsed = perf_counter() - start
    result, plan = solve_grid(grid, slack, hint, 200 * n, workers)
    result.update(current=current, greedy=baseline, greedy_s=elapsed)
    if plan is not None:
        checked = evaluate(rows, plan)
        if not checked or checked["cents"] != result["objective"]:
            raise ValueError("Invalid solver plan")
        if result["bound"] < baseline["cents"]:
            raise ValueError("Invalid bound")
        result["plan"] = checked
        if include_steps:
            result["steps"] = ([0] * n, hint, plan)
    result.pop("objective", None)
    return result


def solve_grid(grid, slack, hint, budget, workers):
    """Each offer stores integer score, units above forecast and markdown cents."""
    built = perf_counter()
    n = len(grid)
    model = cp_model.CpModel()
    flags = []
    shifts = []
    for i, row in enumerate(grid):
        xs = {k: model.new_bool_var("") for k in row}
        model.add_exactly_one(xs.values())
        flags.append(xs)
        shifts.append(sum(k * x for k, x in xs.items()))
        for k, x in xs.items():
            model.add_hint(x, int(k == hint[i]))
        if i % 2:
            model.add(shifts[i - 1] <= shifts[i] + 1)
    pairs = [(x, grid[i][k]) for i, xs in enumerate(flags) for k, x in xs.items()]
    model.add(sum(xs[0] for xs in flags) >= n - n // 5)
    model.add(sum(delta * x for x, (_, delta, _) in pairs) <= slack)
    model.add(sum(spend * x for x, (_, _, spend) in pairs) <= budget)
    model.maximize(sum(v * x for x, (v, _, _) in pairs))
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = workers
    solver.parameters.random_seed = 42
    solver.parameters.max_time_in_seconds = 30
    solver.parameters.linearization_level = 2
    ready = perf_counter()
    status = solver.solve(model)
    end = perf_counter()
    result = dict(
        n=n,
        workers=workers,
        status=solver.status_name(status),
        build_s=ready - built,
        solve_s=end - ready,
    )
    plan = None
    if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        plan = []
        for xs in flags:
            (step,) = (k for k, x in xs.items() if solver.value(x))
            plan.append(step)
        value = sum(row[k][0] for row, k in zip(grid, plan, strict=True))
        bound = solver.best_objective_bound
        if value != solver.objective_value or bound < value:
            raise ValueError("Invalid objective or bound")
        result.update(objective=value, bound=bound, gap=(bound - value) / max(1, abs(value)))
    return result, plan


def verify_small():
    for seed in range(3):
        rows = catalog(6, seed)
        best = max(r["cents"] for plan in product(STEPS, repeat=6) if (r := evaluate(rows, plan)))
        check_optimum(rows, best)

        # All legal ten-product plans have at most two changed prices.
        rows = catalog(10, seed)
        best = 0
        for i, j in combinations(range(10), 2):
            plan = [0] * 10
            for plan[i], plan[j] in product(STEPS, repeat=2):
                checked = evaluate(rows, plan)
                if checked:
                    best = max(best, checked["cents"])
        check_optimum(rows, best)


def check_optimum(rows, best):
    result = benchmark(rows)
    if result["status"] != "OPTIMAL" or result["plan"]["cents"] != best:
        raise ValueError((best, result))


def run():
    # Run each size and seed in a fresh process for a separate RSS high-water mark.
    if len(sys.argv) == 5:
        n, seed, workers = map(int, sys.argv[2:])
        result = benchmark(catalog(n, seed), workers)
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        result.update(seed=seed, peak_mib=rss / (1048576 if sys.platform == "darwin" else 1024))
        print(json.dumps(result))
        return
    print(platform.platform(), platform.python_version(), ortools.__version__, flush=True)
    verify_small()
    print("Six small exhaustive checks passed", flush=True)
    if sys.argv[2:] == ["--parallel"]:
        sizes, workers = (10000,), 8
    elif not sys.argv[2:]:
        sizes, workers = (100, 1000, 10000), 1
    else:
        raise SystemExit("Use --scale or --scale --parallel")
    for n in sizes:
        for seed in range(3):
            subprocess.run(
                [sys.executable, sys.argv[0], "--scale", str(n), str(seed), str(workers)],
                check=True,
            )
