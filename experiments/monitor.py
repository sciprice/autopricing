"""Run via portfolio.py --monitor in the existing isolated environment."""

from collections import defaultdict

import numpy as np
from adaptive import freeze, histories, verify_adaptive
from risk import verify_risk
from scale import catalog, verify_small
from uncertainty import check_ledger, outcomes

CASES = ("Stable", "Surge", "Sudden", "Gradual", "Temporary", "Local", "Flat")
POLICIES = ("Hold", "Greedy", "Standard", "Risk", "Adaptive", "Monitor-hold", "Monitor-risk")
HOLD, RISK, ADAPT = 0, 3, 4
WEEKS = 16


def actions(signals):
    """Return plan indices for each week before consuming its observation."""
    active = False
    calm = 0
    last = ADAPT
    decisions = []
    for t, signal in enumerate(signals):
        target = RISK if active else ADAPT
        last = HOLD if last != HOLD and last != target else target
        decisions.append((HOLD if active else ADAPT, last))
        if t:
            loss = (signals[t - 1] + signal) / 2
            calm = calm + 1 if loss < 0.20 else 0
            if loss > 0.40:
                active = True
            elif calm >= 2:
                active = False
    return np.array(decisions)


def check_monitor():
    # Two high readings, a one-week bridge, then two calm averages to clear.
    expected = [[4, 4], [4, 4], [0, 0], [0, 3], [0, 3], [4, 0], [4, 4]]
    signals = np.array([1, 1, 0, 0, 0, 0, 0], dtype=float)
    np.testing.assert_array_equal(actions(signals), expected)
    for week in range(len(signals)):
        altered = signals.copy()
        altered[week:] = 1 - altered[week:]
        np.testing.assert_array_equal(actions(altered)[: week + 1], expected[: week + 1])
    np.testing.assert_array_equal(actions([0.4] * 5), np.full((5, 2), ADAPT))


def signal(weights, units, low, high):
    return 1 - weights @ ((low - high) / units)


def simulate(inputs, plans, seed, path):
    n = len(inputs)
    units, slope = inputs[:, 2], inputs[:, 3]
    fraction = slope / units
    centered = fraction - fraction.mean()
    weights = centered / (centered @ centered)
    np.testing.assert_allclose(signal(weights, units, slope, 0), 0, atol=1e-12)
    rng = np.random.default_rng([41, n, seed, path])
    shuffled = units * rng.permutation(fraction)
    local = slope.astype(float)
    idx = rng.choice(n, n // 4, replace=False)
    local[idx] = units[idx] * rng.permutation(fraction[idx])
    # Separate random streams keep economic shocks common to all cases.
    panels = [np.random.default_rng([42, n, seed, path, i]) for i in range(len(CASES))]
    records = np.empty((len(CASES), WEEKS, 5, 3))
    signals = np.empty((len(CASES), WEEKS))
    for t in range(WEEKS):
        level = units * rng.uniform(0.8, 1.2, n)
        noise = rng.uniform(0.5, 1.5, n)
        progress = min(1, max(0, (t - 3) / 6))
        curves = (
            slope,
            slope,
            shuffled,
            slope + progress * (shuffled - slope),
            shuffled if t < 8 else slope,
            local,
            np.zeros(n),
        )
        for i, curve in enumerate(curves):
            base = level * (1.2 if t >= 4 and CASES[i] == "Surge" else 1)
            rate = (slope if t < 4 else curve) * noise
            records[i, t] = outcomes(inputs, plans, base, rate)
            low = panels[i].poisson((base + rate) / 2)
            high = panels[i].poisson(np.maximum(0, base - rate) / 2)
            signals[i, t] = signal(weights, units, low, high)
    for case, data, readings in zip(CASES, records, signals, strict=True):
        choices = actions(readings)
        chosen = data[np.arange(WEEKS)[:, None], choices]
        yield case, np.concatenate((data, chosen), axis=1), choices


def report(n, grouped):
    print(f"\n### {n:,} products\n")
    print("| Case | Early | Any | Fallback | Miss | Lag | Risk used |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for case, samples in grouped.items():
        decisions = np.stack([d for _, d in samples])
        active = decisions[:, :, 0] == HOLD
        early = active[:, :5].any(axis=1)
        stop = 8 if case == "Temporary" else WEEKS
        window = active[:, 5:stop]
        hit = window.any(axis=1)
        lag = window.argmax(axis=1)[hit] + 1
        risk = (decisions[:, 4:stop, 1] == RISK).any(axis=1)
        metrics = [
            f"{100 * early.mean():.1f}",
            f"{100 * active.any(axis=1).mean():.1f}",
            f"{100 * active.mean():.1f}",
        ]
        if case in ("Stable", "Surge"):
            metrics += ["—", "—"]
        else:
            metrics += [f"{100 * (~hit).mean():.1f}", f"{lag.mean():.2f}" if len(lag) else "—"]
        print("|", case, "|", " | ".join(metrics), f"| {100 * risk.mean():.1f} |")
    print("\n| Case | Policy | Mean | Window | P05 | Loss | Budget | Rationing |")
    print("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for case, samples in grouped.items():
        data = np.stack([r for r, _ in samples])
        totals = data[:, :, :, 0].sum(axis=1)
        stop = 8 if case == "Temporary" else WEEKS
        exposed = data[:, 4:stop, :, 0].sum(axis=1)
        gains = totals / totals[:, :1] - 1
        for i, policy in enumerate(POLICIES):
            metrics = [
                gains[:, i].mean(),
                (exposed[:, i] / exposed[:, 0] - 1).mean(),
                np.percentile(gains[:, i], 5),
                (totals[:, i] < totals[:, 0] - 1e-6).mean(),
                (data[:, :, i, 1] > 200 * n + 1e-6).mean(),
                data[:, :, i, 2].mean(),
            ]
            print(
                "|",
                case,
                "|",
                policy,
                "|",
                " | ".join(f"{100 * x:.2f}" for x in metrics),
                "|",
                flush=True,
            )


def run():
    verify_small()
    verify_risk()
    verify_adaptive()
    check_ledger()
    check_monitor()
    for n in (100, 1000, 10000):
        grouped = defaultdict(list)
        for seed in (9, 10, 11):
            rows = catalog(n, seed)
            inputs = np.array(rows)
            shifts, observed, _ = histories(inputs, seed)
            frozen, _ = freeze(rows, shifts, {"Accurate": observed["Accurate"]}, seed)
            plans = frozen["Accurate"]
            # Only these policy changes can occur, including the first week.
            for plan in plans:
                if 5 * np.count_nonzero(plan - plans[HOLD]) > n:
                    raise ValueError("Too many price changes")
            for path in range(30):
                for case, data, choices in simulate(inputs, plans, seed, path):
                    if np.any(np.abs(np.diff(choices[:, 1])) == 1):
                        raise ValueError("Missing transition through unchanged prices")
                    grouped[case].append((data, choices))
        report(n, grouped)
