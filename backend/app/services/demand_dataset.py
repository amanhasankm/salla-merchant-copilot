from __future__ import annotations

import pandas as pd


def build_combined_demand_dataset(
    synthetic_demand: pd.DataFrame,
    order_items: pd.DataFrame,
    orders: pd.DataFrame,
) -> pd.DataFrame:

    synthetic = synthetic_demand.copy()

    synthetic["date"] = pd.to_datetime(
        synthetic["date"]
    ).dt.date

    synthetic["quantity"] = pd.to_numeric(
        synthetic["quantity"],
        errors="coerce",
    ).fillna(0)

    synthetic["source"] = "synthetic"

    # -------------------------------------------------
    # Build real Salla demand
    # -------------------------------------------------

    if (
        order_items.empty
        or orders.empty
    ):

        real = pd.DataFrame(
            columns=[
                "product_id",
                "date",
                "quantity",
                "source",
            ]
        )

    else:

        real = order_items.merge(
            orders[
                [
                    "order_id",
                    "order_date",
                ]
            ],
            on="order_id",
            how="inner",
        )

        real["date"] = pd.to_datetime(
            real["order_date"]
        ).dt.date

        real["product_id"] = pd.to_numeric(
            real["product_id"],
            errors="coerce",
        )

        real["quantity"] = pd.to_numeric(
            real["quantity"],
            errors="coerce",
        ).fillna(0)

        real = real[
            [
                "product_id",
                "date",
                "quantity",
            ]
        ]

        real["source"] = "salla"

    # -------------------------------------------------
    # Combine
    # -------------------------------------------------

    combined = pd.concat(
        [
            synthetic[
                [
                    "product_id",
                    "date",
                    "quantity",
                    "source",
                ]
            ],
            real,
        ],
        ignore_index=True,
    )

    combined["product_id"] = pd.to_numeric(
        combined["product_id"],
        errors="coerce",
    )

    combined["quantity"] = pd.to_numeric(
        combined["quantity"],
        errors="coerce",
    ).fillna(0)

    combined = combined.dropna(
        subset=["product_id"]
    )

    combined["product_id"] = (
        combined["product_id"]
        .astype(int)
    )

    combined = combined.sort_values(
        [
            "product_id",
            "date",
        ]
    ).reset_index(
        drop=True
    )

    return combined