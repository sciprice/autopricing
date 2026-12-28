# /// script
# requires-python = ">=3.14,<3.15"
# dependencies = ["ortools==9.15.6755"]
# ///
"""One-day synthetic pricing comparison. Run with uv run --locked --script."""

import platform
import sys
from itertools import product
from random import Random
from statistics import median
from time import perf_counter_ns
from typing import NamedTuple

import ortools
from ortools.sat.python import cp_model


class Offer(NamedTuple):
    price: int  # cents
    units: int
    contribution: int  # cents


def generate(size, seed):
    rng = Random(seed)
    rows = []
    for _ in range(size):
        cost = rng.randint(150, 400)
        base = rng.randint(20, 40)
        slope = rng.randint(2, 6)
        row = []
        for step in range(4):
            price = 500 + 100 * step
            units = base - slope * step
            row.append(Offer(price, units, (price - cost) * units))
        rows.append(row)
    return rows


def feasible(plan, capacity):
    return sum(o.units for o in plan) <= capacity and plan[1].price >= plan[0].price + 100


def exhaustive(rows, capacity):
    return max(
        (sum(o.contribution for o in plan) for plan in product(*rows) if feasible(plan, capacity)),
        default=None,
    )


def solve(rows, capacity):
    model = cp_model.CpModel()
    choices = []
    for i, row in enumerate(rows):
        flags = [model.new_bool_var(f"x_{i}_{j}") for j in range(len(row))]
        model.add_exactly_one(flags)
        choices.append(flags)
    pairs = [
        (x, o)
        for flags, row in zip(choices, rows, strict=True)
        for x, o in zip(flags, row, strict=True)
    ]
    prices = [
        sum(x * o.price for x, o in zip(flags, row, strict=True))
        for flags, row in zip(choices, rows, strict=True)
    ]
    model.add(prices[1] - prices[0] >= 100)
    model.add(sum(x * o.units for x, o in pairs) <= capacity)
    model.maximize(sum(x * o.contribution for x, o in pairs))
    solver = cp_model.CpSolver()
    solver.parameters.num_workers = 1
    solver.parameters.random_seed = 42
    solver.parameters.max_time_in_seconds = 10
    status = solver.solve(model)
    if status == cp_model.INFEASIBLE:
        return None
    if status != cp_model.OPTIMAL:
        raise RuntimeError(solver.status_name(status))
    plan = []
    for flags, row in zip(choices, rows, strict=True):
        (chosen,) = (o for x, o in zip(flags, row, strict=True) if solver.value(x))
        plan.append(chosen)
    value = sum(o.contribution for o in plan)
    if not feasible(plan, capacity) or value != solver.objective_value:
        raise ValueError(f"Invalid solution: {plan}")
    return value


def timed(fn, *args):
    start = perf_counter_ns()
    result = fn(*args)
    return result, (perf_counter_ns() - start) / 1e6


def main():
    print(platform.platform(), platform.python_version(), ortools.__version__)
    # At cost 100, both first-product options contribute 200 cents.
    tied = [[Offer(200, 2, 200), Offer(300, 1, 200)], [Offer(400, 1, 300)]]
    for capacity, expected in [(3, 500), (2, 500), (1, None)]:
        for fn in (exhaustive, solve):
            if fn(tied, capacity) != expected:
                raise ValueError((fn.__name__, capacity))
    print("Hand checks passed: tie, binding capacity, infeasible")
    print("products combinations optimal infeasible exhaustive_ms cp_sat_ms")
    for size in (3, 6, 9):
        times = [[], []]
        optimal = 0
        for seed in range(10):
            rows = generate(size, seed)
            capacity = 20 * size
            for repeat in range(3):
                results = []
                for i in (0, 1) if (seed + repeat) % 2 == 0 else (1, 0):
                    result, ms = timed((exhaustive, solve)[i], rows, capacity)
                    times[i].append(ms)
                    results.append(result)
                if results[0] != results[1]:
                    raise ValueError((size, seed, repeat, results))
            optimal += results[0] is not None
        print(size, 4**size, optimal, 10 - optimal, *(f"{median(t):.3f}" for t in times))


if __name__ == "__main__":
    if sys.argv[1:] == ["--hierarchy"]:
        from hierarchy import run

        run()
    elif sys.argv[1:] == ["--monitor"]:
        from monitor import run

        run()
    elif sys.argv[1:] == ["--adaptive"]:
        from adaptive import run

        run()
    elif sys.argv[1:] == ["--risk"]:
        from risk import run

        run()
    elif sys.argv[1:] == ["--uncertainty"]:
        from uncertainty import run

        run()
    elif sys.argv[1:2] == ["--scale"]:
        from scale import run

        run()
    else:
        main()
