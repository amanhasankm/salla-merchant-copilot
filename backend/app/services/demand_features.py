from __future__ import annotations

import pandas as pd


def build_demand_features(
    demand: pd.DataFrame,
    products: pd.DataFrame,
    inventory: pd.DataFrame | None = None,
) -> pd.DataFrame:

    if demand.empty:
        return pd.DataFrame()

    df = demand.copy()

    df["date"] = pd.to_datetime(
        df["date"]
    )

    df["quantity"] = pd.to_numeric(
        df["quantity"],
        errors="coerce",
    ).fillna(0)

    df["product_id"] = pd.to_numeric(
        df["product_id"],
        errors="coerce",
    )

    df = df.dropna(
        subset=["product_id"]
    )

    df["product_id"] = (
        df["product_id"]
        .astype(int)
    )

    df = df.sort_values(
        [
            "product_id",
            "date",
        ]
    )

    results = []

    for product_id, group in df.groupby(
        "product_id"
    ):

        group = group.sort_values(
            "date"
        )

        quantities = group[
            "quantity"
        ]

        total_demand = (
            quantities.sum()
        )

        days = len(group)

        average_daily_demand = (
            quantities.mean()
            if days
            else 0
        )

        last_7 = quantities.tail(7)

        last_14 = quantities.tail(14)

        last_30 = quantities.tail(30)

        demand_7_day = (
            last_7.sum()
        )

        demand_14_day = (
            last_14.sum()
        )

        demand_30_day = (
            last_30.sum()
        )

        average_7_day = (
            last_7.mean()
            if len(last_7)
            else 0
        )

        average_14_day = (
            last_14.mean()
            if len(last_14)
            else 0
        )

        average_30_day = (
            last_30.mean()
            if len(last_30)
            else 0
        )

        demand_std = (
            quantities.std()
            if days > 1
            else 0
        )

        if average_30_day > 0:

            demand_trend = (
                average_7_day
                / average_30_day
            )

        else:

            demand_trend = 0

        latest_date = group[
            "date"
        ].max()

        results.append(
            {
                "product_id": product_id,
                "total_historical_demand": float(
                    total_demand
                ),
                "days_of_history": int(
                    days
                ),
                "average_daily_demand": float(
                    average_daily_demand
                ),
                "demand_7_day": float(
                    demand_7_day
                ),
                "demand_14_day": float(
                    demand_14_day
                ),
                "demand_30_day": float(
                    demand_30_day
                ),
                "average_7_day": float(
                    average_7_day
                ),
                "average_14_day": float(
                    average_14_day
                ),
                "average_30_day": float(
                    average_30_day
                ),
                "demand_std": float(
                    demand_std
                ),
                "demand_trend": float(
                    demand_trend
                ),
                "last_demand_date": latest_date.date(),
            }
        )

    features = pd.DataFrame(
        results
    )

    # -------------------------------------------------
    # Add product information
    # -------------------------------------------------

    product_columns = [
        "product_id",
        "name",
        "price",
        "sku",
        "status",
        "is_available",
    ]

    available_columns = [
        column
        for column in product_columns
        if column in products.columns
    ]

    features = features.merge(
        products[
            available_columns
        ],
        on="product_id",
        how="left",
    )

    # -------------------------------------------------
    # Add inventory
    # -------------------------------------------------

    if (
        inventory is not None
        and not inventory.empty
    ):

        inventory_copy = (
            inventory.copy()
        )

        inventory_copy[
            "product_id"
        ] = pd.to_numeric(
            inventory_copy[
                "product_id"
            ],
            errors="coerce",
        )

        inventory_copy = (
            inventory_copy.dropna(
                subset=["product_id"]
            )
        )

        inventory_copy[
            "product_id"
        ] = (
            inventory_copy[
                "product_id"
            ].astype(int)
        )

        latest_inventory = (
            inventory_copy.sort_values(
                "date"
            )
            .groupby(
                "product_id"
            )
            .tail(1)
        )

        if "quantity" in latest_inventory:

            latest_inventory = (
                latest_inventory[
                    [
                        "product_id",
                        "quantity",
                    ]
                ].rename(
                    columns={
                        "quantity":
                        "current_inventory"
                    }
                )
            )

            features = features.merge(
                latest_inventory,
                on="product_id",
                how="left",
            )

    # -------------------------------------------------
    # Inventory intelligence
    # -------------------------------------------------

    if "current_inventory" in features.columns:

        features[
            "current_inventory"
        ] = pd.to_numeric(
            features[
                "current_inventory"
            ],
            errors="coerce",
        )

        features[
            "days_of_inventory"
        ] = (
            features[
                "current_inventory"
            ]
            / features[
                "average_daily_demand"
            ].replace(
                0,
                pd.NA,
            )
        )

    return features.sort_values(
        "average_daily_demand",
        ascending=False,
    ).reset_index(
        drop=True
    )