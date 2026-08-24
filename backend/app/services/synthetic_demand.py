from __future__ import annotations

from datetime import date, timedelta
import random

import pandas as pd


def generate_synthetic_demand(
    products: pd.DataFrame,
    days: int = 90,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate synthetic historical daily demand
    using the real Salla product catalogue.

    This is for ML development/testing only.
    It does NOT modify Salla orders.
    """

    if products.empty:
        return pd.DataFrame(
            columns=[
                "product_id",
                "date",
                "quantity",
            ]
        )

    random.seed(seed)

    end_date = date.today()
    start_date = (
        end_date
        - timedelta(days=days - 1)
    )

    records = []

    for _, product in products.iterrows():

        product_id = int(
            product["product_id"]
        )

        # Different products get different
        # demand levels.
        demand_profile = random.choice(
            [
                "slow",
                "normal",
                "fast",
            ]
        )

        if demand_profile == "slow":
            base_demand = random.uniform(
                0.2,
                2.0,
            )

        elif demand_profile == "normal":
            base_demand = random.uniform(
                1.5,
                5.0,
            )

        else:
            base_demand = random.uniform(
                4.0,
                12.0,
            )

        for day_offset in range(days):

            current_date = (
                start_date
                + timedelta(
                    days=day_offset
                )
            )

            # Weekend effect
            weekday = (
                current_date.weekday()
            )

            if weekday >= 5:
                weekend_factor = random.uniform(
                    1.05,
                    1.35,
                )
            else:
                weekend_factor = 1.0

            # Gradual trend
            trend_factor = (
                1.0
                + (
                    day_offset / days
                )
                * random.uniform(
                    -0.10,
                    0.25,
                )
            )

            # Random daily variation
            noise = random.uniform(
                0.65,
                1.35,
            )

            demand = (
                base_demand
                * weekend_factor
                * trend_factor
                * noise
            )

            quantity = max(
                0,
                round(demand),
            )

            records.append(
                {
                    "product_id": product_id,
                    "date": current_date,
                    "quantity": float(
                        quantity
                    ),
                }
            )

    return pd.DataFrame(
        records,
        columns=[
            "product_id",
            "date",
            "quantity",
        ],
    )