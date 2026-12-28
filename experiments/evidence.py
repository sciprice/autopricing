# /// script
# requires-python = ">=3.14,<3.15"
# dependencies = ["ortools==9.15.6755", "scipy>=1.15,<2", "numpy>=2,<3"]
# ///
"""Paired evaluation. Run with uv run --locked --script experiments/evidence.py."""

from collections import defaultdict
from math import exp

import numpy as np
from adaptive import freeze, histories, verify_adaptive
from hierarchy import GROUPS, LABELS, check_hierarchy, decisions, panel, path_cases, selective
from monitor import ADAPT, HOLD, RISK, WEEKS, check_monitor
from risk import verify_risk
from scale import catalog, verify_small
from scipy.special import pdtrc
from uncertainty import check_ledger, outcomes

POLICIES = (*LABELS, "Corrected", "Calibrated", "Evidence")
SEEDS = (15, 16, 17)


def conditional(mu, cap):
    # E[X | X >= c] = mu P(X >= c-1) / P(X >= c).
    previous = np.where(cap == 1, 1, pdtrc(np.maximum(cap - 2, 0), mu))
    return mu * previous / pdtrc(cap - 1, mu)


def observe(rng, inputs, levels, rates):
    raw, stats, records = [], [], []
    for level, rate in zip(levels, rates, strict=True):
        response, counts = panel(rng, inputs, level, rate, records=records)
        raw.append(response)
        stats.append(counts)
    fixed = np.full((WEEKS, len(inputs)), np.nan)
    capped = fixed.copy()
    for t, (idx, cap, low, high) in enumerate(records):
        q, s = inputs[idx, 2], inputs[idx, 3]
        capped[t, idx] = 2 * (low - high) / q
        difference = np.zeros(len(idx))
        for sign, sales in ((1, low), (-1, high)):
            hit = sales == cap
            difference += sign * sales
            mean = (q[hit] + sign * s[hit]) / 4
            difference[hit] += sign * (conditional(mean, cap[hit]) - sales[hit])
        fixed[t, idx] = 2 * difference / q
    return (np.stack(raw), fixed), np.array(stats)[:, 4], capped


def scores(history, inputs, groups):
    q = inputs[:, 2]
    x = inputs[:, 3] / q
    variance = 2.4 / q + x * x / 12
    for t in range(WEEKS):
        block = history[max(0, t - 4) : t]
        count = np.isfinite(block).sum(axis=0)
        residual = count * x - np.nansum(block, axis=0)
        item = np.where(
            (count >= 2) & (abs(residual) > 0.20 * count),
            abs(residual) / np.sqrt(np.maximum(count, 1) * variance),
            0,
        )

        def pool(v):
            return np.bincount(groups, weights=v)

        size = pool(count)
        centered = x - (pool(count * x) / np.maximum(size, 1))[groups]
        denom = pool(count * centered**2)
        loss = pool(centered * residual)
        error = np.sqrt(pool(count * variance * centered**2))
        category = np.where(
            (size >= 12) & (denom > 1e-12) & (loss > 0.4 * denom),
            loss / np.maximum(error, 1e-12),
            0,
        )

        centered = x - (count * x).sum() / max(1, count.sum())
        denom = (count * centered**2).sum()
        loss = (centered * residual).sum()
        error = np.sqrt((count * variance * centered**2).sum())
        valid = count.sum() >= 24 and denom > 1e-12
        global_z = loss / error if valid and loss > 0.4 * denom else 0
        yield global_z, category, item, valid and loss < 0.2 * denom


def calibrate(n, groups):
    controls = []
    for surge in (False, True):
        maxima = []
        for seed in SEEDS:
            inputs = np.array(catalog(n, seed))
            for path in range(50):
                rng = np.random.default_rng([45, n, seed, path, int(surge)])
                level = inputs[:, 2] * rng.uniform(0.8, 1.2, (WEEKS, n))
                if surge:
                    level[4:] *= 1.2
                rates = inputs[:, 3] * rng.uniform(0.5, 1.5, (WEEKS, n))
                histories_, _, _ = observe(rng, inputs, level, rates)
                maxima.append(
                    [
                        np.max(
                            [(z, g.max(), i.max()) for z, g, i, _ in scores(h, inputs, groups)],
                            axis=0,
                        )
                        for h in histories_
                    ]
                )
        ordered = np.sort(maxima, axis=0)
        ranks = np.ceil((len(maxima) + 1) * np.array([0.98, 0.98, 0.99])).astype(int) - 1
        controls.append(np.stack([ordered[r, :, j] for j, r in enumerate(ranks)], axis=1))
    return np.maximum(*controls)


def calibrated(inputs, groups, plans, history, limits):
    active = False
    calm = 0
    last = ADAPT
    for z, g, i, quiet in scores(history, inputs, groups):
        calm = calm + 1 if quiet else 0
        if z > limits[0]:
            active = True
        elif calm >= 2:
            active = False
        target = RISK if active else ADAPT
        last = HOLD if last != HOLD and last != target else target
        flags = (g[groups] > limits[1]) | (i > limits[2])
        selected = plans[last]
        if last == ADAPT and flags.any():
            selected = selective(inputs, selected, flags)
        yield selected, last != ADAPT or flags.any()


def legacy(inputs, groups, plans, history):
    for hold, risk, selected, flags in decisions(inputs, groups, plans, history):
        yield selected, risk != ADAPT or flags.any(), hold, risk


def evaluate(inputs, groups, plans, limits, base, rate, affected, rng):
    (raw, fixed), cost, capped = observe(rng, inputs, base, rate)
    streams = (
        legacy(inputs, groups, plans, raw),
        legacy(inputs, groups, plans, fixed),
        calibrated(inputs, groups, plans, raw, limits[0]),
        calibrated(inputs, groups, plans, fixed, limits[1]),
    )
    records, alarms, reach = [], [], []
    previous = np.zeros((4, len(inputs)), dtype=int)
    for t, week in enumerate(zip(*streams, strict=True)):
        hold, risk = week[0][2:]
        selected = np.stack([p[0] for p in week])
        if (np.count_nonzero(selected != previous, axis=1) * 5 > len(inputs)).any() or (
            -selected @ inputs[:, 3] > inputs[:, 2].sum() // 100
        ).any():
            raise ValueError("Invalid monitored plan")
        previous = selected
        steps = np.vstack((plans, plans[hold], plans[risk], selected))
        scored = outcomes(inputs, steps, base[t], rate[t])
        scored[5:, 0] -= cost[t]
        records.append(scored)
        alarms.append([p[1] for p in week])
        changed = (selected != plans[ADAPT]) & (plans[ADAPT] != 0)
        reach.append([(changed & affected).sum(axis=1), (changed & ~affected).sum(axis=1)])
    # The true rate enters diagnostics only, after pricing decisions.
    error = []
    for observed in (raw, fixed, capped):
        d = observed - rate / inputs[:, 2]
        error.append([np.nansum(abs(d)), np.isfinite(d).sum()])
    eligible = plans[ADAPT] != 0
    return (
        np.stack(records),
        np.array(alarms),
        np.array(reach),
        np.array(error),
        np.array([(eligible & affected).sum(), (eligible & ~affected).sum()]),
    )


def fmt(numbers):
    return " | ".join(f"{100 * x:.2f}" if np.isfinite(x) else "—" for x in numbers)


def report(n, limits, grouped):
    print(f"\n### {n:,} products\n")
    for label, row in zip(("Complete pairs", "Corrected"), limits, strict=True):
        print(label + " thresholds were " + ", ".join(f"{v:.4f}" for v in row) + ".\n")
    print("| Case | Raw usable | Corrected usable | Raw MAE | Corrected MAE | Capped MAE |")
    print("| --- | ---: | ---: | ---: | ---: | ---: |")
    for name, samples in grouped.items():
        err = np.sum([s[3] for s in samples], axis=0)
        if err[1, 1] != err[2, 1]:
            raise ValueError("Mismatched sales samples")
        print(
            "|",
            name,
            "|",
            fmt([*(err[:2, 1] / (len(samples) * WEEKS * n)), *(err[:, 0] / err[:, 1])]),
            "|",
        )
    print("\n| Case | Policy | Alarm | Miss | Reach | Spill |")
    print("| --- | --- | ---: | ---: | ---: | ---: |")
    for name, samples in grouped.items():
        _, alarms, reach, _, eligible = map(np.stack, zip(*samples, strict=True))
        stop = 8 if name == "Temporary" else WEEKS
        denom = eligible.sum(axis=0) * (stop - 4)
        changed = reach[:, 4:stop].sum(axis=(0, 1))
        for i, label in enumerate(POLICIES[-4:]):
            miss = (
                np.nan
                if name in ("Stable", "Surge")
                else (~alarms[:, 5:stop, i].any(axis=1)).mean()
            )
            print(
                "|",
                name,
                "|",
                label,
                "|",
                fmt(
                    [
                        alarms[:, :, i].any(axis=1).mean(),
                        miss,
                        *[
                            v / d if d else np.nan
                            for v, d in zip(changed[:, i], denom, strict=True)
                        ],
                    ]
                ),
                "|",
            )
    print("\n| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for name, samples in grouped.items():
        data = np.stack([s[0] for s in samples])
        stop = 8 if name == "Temporary" else WEEKS
        total = data[:, :, :, 0].sum(axis=1)
        window = data[:, 4:stop, :, 0].sum(axis=1)
        for i, label in enumerate(POLICIES):
            gains = total[:, i] / total[:, 0] - 1
            print(
                "|",
                name,
                "|",
                label,
                "|",
                fmt(
                    [
                        gains.mean(),
                        (window[:, i] / window[:, 0] - 1).mean(),
                        np.percentile(gains, 5),
                        (total[:, i] < total[:, 0] - 1e-6).mean(),
                        (data[:, :, i, 1] > 200 * n + 1e-6).mean(),
                        data[:, :, i, 2].mean(),
                    ]
                ),
                "|",
                flush=True,
            )


def checks():
    # Censoring does not change recorded sales below the cap or fill missing pairs.
    inputs = np.array(catalog(100, 9))
    groups = np.repeat(np.arange(4), 25)
    levels = np.tile(inputs[:, 2], (WEEKS, 1))
    rates = np.tile(inputs[:, 3], (WEEKS, 1))
    (raw, fixed), _, capped = observe(np.random.default_rng(91), inputs, levels, rates)
    mask = np.isfinite(raw)
    np.testing.assert_array_equal(fixed[mask], raw[mask])
    np.testing.assert_array_equal(np.isnan(fixed), np.isnan(capped))
    if not (np.isfinite(fixed) & ~mask).any():
        raise ValueError("Expected stockout examples")
    # An empty panel is not evidence of a change. Replacing observations
    # starting in week nine must leave that decision and all earlier ones intact.
    blank = np.full_like(fixed, np.nan)
    plans = np.zeros((5, 100), dtype=int)
    plans[ADAPT, 1] = 1
    limits = np.ones(3)
    if any(flag for _, flag in calibrated(inputs, groups, plans, blank, limits)):
        raise ValueError("Missing panel triggered intervention")
    changed = fixed.copy()
    changed[8:] = 0
    before = list(calibrated(inputs, groups, plans, fixed, limits))
    after = list(calibrated(inputs, groups, plans, changed, limits))
    for (a, b), (c, d) in zip(before[:9], after[:9], strict=True):
        np.testing.assert_array_equal(a, c)
        np.testing.assert_equal(b, d)
    verify_small()
    verify_risk()
    verify_adaptive()
    check_ledger()
    check_monitor()
    check_hierarchy()
    np.testing.assert_allclose(
        conditional(np.array([2.0, 2.0]), np.array([1, 2])),
        [2 / (1 - exp(-2)), 2 * (1 - exp(-2)) / (1 - 3 * exp(-2))],
        rtol=1e-12,
        atol=0,
    )


def run():
    checks()
    for n, k in GROUPS.items():
        groups = np.repeat(np.arange(n // 2) * k // (n // 2), 2)
        limits = calibrate(n, groups)
        grouped = defaultdict(list)
        for seed in SEEDS:
            rows = catalog(n, seed)
            inputs = np.array(rows)
            shifts, observed, _ = histories(inputs, seed)
            frozen, _ = freeze(rows, shifts, {"Accurate": observed["Accurate"]}, seed)
            for path in range(30):
                for name, *args in path_cases(inputs, groups, seed, path):
                    grouped[name].append(
                        evaluate(inputs, groups, frozen["Accurate"], limits, *args)
                    )
        report(n, limits, grouped)


if __name__ == "__main__":
    run()
