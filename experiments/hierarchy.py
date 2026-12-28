"""Run through portfolio.py --hierarchy using the existing isolated lock."""

from collections import defaultdict
from statistics import NormalDist

import numpy as np
from adaptive import freeze, histories, verify_adaptive
from monitor import ADAPT, CASES, POLICIES, WEEKS, actions, check_monitor
from risk import verify_risk
from scale import catalog, verify_small
from uncertainty import check_ledger, outcomes

NAMES = (*CASES, "Cluster", "Sparse")
LABELS = (*POLICIES, "Hierarchy")
GROUPS = {100: 4, 1000: 8, 10000: 20}


def panel(rng, inputs, level, rate, *, records=None):
    n = len(inputs)
    idx = np.flatnonzero(rng.random(n) < 0.30)
    missing = rng.random(len(idx)) < 0.15
    divisor = np.where(rng.random(len(idx)) < 0.25, 5, 2)
    cap = (inputs[idx, 4] + divisor - 1) // divisor
    low = np.minimum(cap, rng.poisson((level[idx] + rate[idx]) / 4))
    high = np.minimum(cap, rng.poisson(np.maximum(0, level[idx] - rate[idx]) / 4))
    if records is not None:
        records.append((idx[~missing], cap[~missing], low[~missing], high[~missing]))
    censored = ~missing & ((low == cap) | (high == cap))
    keep = ~(missing | censored)
    cost = 100 * len(idx) + 5 * (low + high).sum()
    response = np.full(n, np.nan)
    response[idx[keep]] = 2 * (low[keep] - high[keep]) / inputs[idx[keep], 2]
    return response, [len(idx), missing.sum(), censored.sum(), keep.sum(), cost]


def catalog_loss(x, response):
    mask = np.isfinite(response)
    if mask.sum() < 8:
        return np.nan
    centered = x[mask] - x[mask].mean()
    denom = centered @ centered
    if denom < 1e-12:
        return np.nan
    return 1 - (centered @ response[mask]) / denom


def screens(history, x, variance, groups, cutoffs):
    count = np.isfinite(history).sum(axis=0)
    residual = count * x - np.nansum(history, axis=0)
    item = (
        (count >= 2)
        & (abs(residual) > 0.2 * count)
        & (abs(residual) > cutoffs[1] * np.sqrt(count * variance))
    )

    def pool(weight):
        return np.bincount(groups, weights=weight)

    size = pool(count)
    centered = x - (pool(count * x) / np.maximum(size, 1))[groups]
    denom = pool(count * centered**2)
    loss = pool(centered * residual)
    error = np.sqrt(pool(count * variance * centered**2))
    category = (size >= 12) & (denom > 1e-12) & (loss > 0.4 * denom) & (loss > cutoffs[0] * error)
    return category[groups], item


def selective(inputs, plan, flagged):
    # Pairs remain intact. Removing whole pairs never increases markdown spend.
    selected = plan.copy()
    selected.reshape(-1, 2)[flagged.reshape(-1, 2).any(axis=1)] = 0
    delta = (-selected * inputs[:, 3]).reshape(-1, 2).sum(axis=1)
    excess = delta.sum() - inputs[:, 2].sum() // 100
    if excess > 0:
        order = np.argsort(-delta, kind="stable")
        stop = np.searchsorted(np.cumsum(np.maximum(delta[order], 0)), excess) + 1
        selected.reshape(-1, 2)[order[:stop]] = 0
    return selected


def path_cases(inputs, groups, seed, path):
    n = len(inputs)
    q, s = inputs[:, 2], inputs[:, 3]
    x = s / q
    rng = np.random.default_rng([43, n, seed, path])
    shuffled = q * rng.permutation(x)
    partial = {}
    cluster = rng.choice(GROUPS[n], GROUPS[n] // 4, replace=False)
    for name, idx in [
        ("Local", rng.choice(n, n // 4, replace=False)),
        ("Cluster", np.flatnonzero(np.isin(groups, cluster))),
        ("Sparse", rng.choice(n, n // 10, replace=False)),
    ]:
        mask = np.zeros(n, dtype=bool)
        mask[idx] = True
        rate = s.astype(float)
        rate[idx] = q[idx] * rng.permutation(x[idx])
        partial[name] = rate, mask
    levels = q * rng.uniform(0.8, 1.2, (WEEKS, n))
    noise = rng.uniform(0.5, 1.5, (WEEKS, n))
    for i, name in enumerate(NAMES):
        base = levels.copy()
        rate = np.broadcast_to(s, (WEEKS, n)).astype(float)
        affected = np.zeros(n, dtype=bool)
        if name in partial:
            rate[4:], affected = partial[name]
        elif name == "Surge":
            base[4:] *= 1.2
        elif name != "Stable":
            affected[:] = True
            if name == "Flat":
                rate[4:] = 0
            elif name == "Gradual":
                rate[4:] += np.minimum(1, np.arange(1, 13)[:, None] / 6) * (shuffled - s)
            else:
                rate[4 : 8 if name == "Temporary" else WEEKS] = shuffled
        yield name, base, rate * noise, affected, np.random.default_rng([44, n, seed, path, i])


def decisions(inputs, groups, plans, evidence):
    n = len(inputs)
    x = inputs[:, 3] / inputs[:, 2]
    variance = 2.4 / inputs[:, 2] + x**2 / 12
    z = NormalDist().inv_cdf
    cutoffs = z(1 - 0.025 / GROUPS[n]), z(1 - 0.025 / (2 * n))
    choices = actions([catalog_loss(x, row) for row in evidence])
    previous = plans[0]
    for t, (hold, risk) in enumerate(choices):
        flags = np.zeros((2, n), dtype=bool)
        selected = plans[risk]
        if risk == ADAPT and t >= 2:
            flags[:] = screens(evidence[max(0, t - 4) : t], x, variance, groups, cutoffs)
            if flags.any():
                selected = selective(inputs, selected, flags.any(axis=0))
        if 5 * np.count_nonzero(selected != previous) > n or (
            -selected @ inputs[:, 3] > inputs[:, 2].sum() // 100
        ):
            raise ValueError("Infeasible transition")
        previous = selected
        yield hold, risk, selected, flags


def simulate(inputs, groups, plans, base, rate, affected, rng):
    evidence, stats = zip(
        *(panel(rng, inputs, b, r) for b, r in zip(base, rate, strict=True)), strict=True
    )
    evidence = np.stack(evidence)
    stats = np.array(stats)
    results = []
    activity = []
    group_seen = np.zeros(len(inputs), dtype=bool)
    for t, (hold, risk, selected, flags) in enumerate(decisions(inputs, groups, plans, evidence)):
        scored = outcomes(
            inputs, np.vstack((plans, plans[hold], plans[risk], selected)), base[t], rate[t]
        )
        scored[5:, 0] -= stats[t, 4]
        results.append(scored)
        changed = (selected != plans[ADAPT]) & (plans[ADAPT] != 0)
        if t >= 5:
            group_seen |= flags[0]
        activity.append(
            [
                risk != ADAPT,
                flags[0].any(),
                flags[1].any(),
                (changed & affected).sum(),
                (changed & ~affected).sum(),
            ]
        )
    eligible = plans[ADAPT] != 0
    return (
        np.stack(results),
        stats.sum(axis=0),
        np.array(activity),
        [(eligible & affected).sum(), (eligible & ~affected).sum()],
        ((group_seen & affected).sum(), affected.sum()),
    )


def report(n, grouped):
    print(f"\n### {n:,} products\n")
    print("| Case | Usable | Missing | Censored | Cost | Global | Group | Item | Reach | Spill |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for case, samples in grouped.items():
        data, stats, active, eligible, seen = map(np.stack, zip(*samples, strict=True))
        sampled, missing, censored, usable, cost = stats.sum(axis=0)
        if sampled != missing + censored + usable:
            raise ValueError("Observation counts disagree")
        metrics = [
            usable / (n * len(samples) * WEEKS),
            missing / sampled,
            censored / sampled,
            cost / data[:, :, 0, 0].sum(),
            *active[:, :, :3].any(axis=1).mean(axis=0),
        ]
        stop = 8 if case == "Temporary" else WEEKS
        cells = [f"{100 * x:.2f}" for x in metrics]
        for j in range(2):
            denom = eligible[:, j].sum() * (stop - 4)
            num = active[:, 4:stop, 3 + j].sum()
            cells.append(f"{100 * num / denom:.2f}" if denom else "—")
        if case == "Cluster":
            found, affected = seen.sum(axis=0)
            recall = 100 * found / affected
        print("|", case, "|", " | ".join(cells), "|", flush=True)
    print(f"\nCluster category coverage after onset was {recall:.2f}%.")
    print("\n| Case | Policy | Net | Window | P05 | Loss | Budget | Rationing |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for case, samples in grouped.items():
        data = np.stack([s[0] for s in samples])
        stop = 8 if case == "Temporary" else WEEKS
        total = data[:, :, :, 0].sum(axis=1)
        window = data[:, 4:stop, :, 0].sum(axis=1)
        for i, label in enumerate(LABELS):
            gains = total[:, i] / total[:, 0] - 1
            metrics = [
                gains.mean(),
                (window[:, i] / window[:, 0] - 1).mean(),
                np.percentile(gains, 5),
                (total[:, i] < total[:, 0] - 1e-6).mean(),
                (data[:, :, i, 1] > 200 * n + 1e-6).mean(),
                data[:, :, i, 2].mean(),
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


def check_hierarchy():
    n = 100
    inputs = np.array(catalog(n, 9))
    groups = np.repeat(np.arange(4), 25)
    x = inputs[:, 3] / inputs[:, 2]
    np.testing.assert_allclose(catalog_loss(x, x), 0, atol=1e-12)
    if not np.isnan(catalog_loss(x, np.full(n, np.nan))):
        raise ValueError("Missing exposure must not supply evidence")
    history = np.tile(x, (8, 1))
    history[:4, :25] = 0
    history[:4, 40] = -5
    plans = np.zeros((5, n), dtype=int)
    decisions_before = list(decisions(inputs, groups, plans, history))
    flags = decisions_before[4][-1]
    if not flags[0, :25].all() or not flags[1, 40]:
        raise ValueError("Expected category and item flags")
    history[4:] = np.nan
    for a, b in zip(
        decisions_before[:5], list(decisions(inputs, groups, plans, history))[:5], strict=True
    ):
        for old, new in zip(a, b, strict=True):
            np.testing.assert_array_equal(old, new)
    # Removing an offsetting increase must not leave a capacity violation.
    fixture = np.array([[999, 400, 10, 4, 20]] * 4)
    result = selective(fixture, np.array([0, 1, -1, 0]), np.array([True, False, False, False]))
    np.testing.assert_array_equal(result, np.zeros(4))


def run():
    check_hierarchy()
    verify_small()
    verify_risk()
    verify_adaptive()
    check_ledger()
    check_monitor()
    for n, k in GROUPS.items():
        groups = np.repeat(np.arange(n // 2) * k // (n // 2), 2)
        grouped = defaultdict(list)
        for seed in (12, 13, 14):
            rows = catalog(n, seed)
            inputs = np.array(rows)
            shifts, observed, _ = histories(inputs, seed)
            frozen, _ = freeze(rows, shifts, {"Accurate": observed["Accurate"]}, seed)
            plans = frozen["Accurate"]
            for path in range(30):
                for case, *args in path_cases(inputs, groups, seed, path):
                    grouped[case].append(simulate(inputs, groups, plans, *args))
        report(n, grouped)
