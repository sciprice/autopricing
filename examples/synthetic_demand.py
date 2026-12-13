"""Run the AutoPricing workflow on a reproducible synthetic series."""

from datetime import date, timedelta
from random import Random

from autopricing import Observation, fit_demand


def main() -> None:
    rng = Random(2026)
    first_period = date(2025, 1, 1)
    observations = []
    for day in range(84):
        price = rng.choice([8, 9, 10, 11, 12])
        units = max(0, round(120 - 7 * price + rng.gauss(0, 4)))
        observations.append(Observation(first_period + timedelta(days=day), price, units))

    study = fit_demand(observations, validation_size=14, test_size=14)
    print(f"Selected model: {study.model_name}")
    print(f"Held-out MAE: {study.test_mae:.2f} units")
    print(f"Held-out mean benchmark MAE: {study.mean_baseline_test_mae:.2f} units")
    print("Illustrative scenario projections (price, units, contribution):")
    for scenario in study.scenarios([8, 10, 12], unit_cost=5):
        print(
            f"{scenario.price:>5.2f} {scenario.projected_units:>6.2f}"
            f" {scenario.projected_contribution:>8.2f}"
        )


if __name__ == "__main__":
    main()
