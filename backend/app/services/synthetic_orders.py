from __future__ import annotations

from datetime import date, timedelta
import random

import pandas as pd


# ============================================================
# Synthetic Merchant Order Generator
# ============================================================
#
# Purpose:
# Create believable historical transactions for the demo
# when the connected Salla store has limited order history.
#
# IMPORTANT:
# - Synthetic data is never sent to Salla.
# - Real Salla product IDs/SKUs are preserved.
# - Product names/prices come from the connected catalogue.
# - Demand is generated using stable business profiles.
# ============================================================


# ------------------------------------------------------------
# Product demand profiles
# ------------------------------------------------------------

DEMAND_PROFILES = {
    "very_fast": {
        "min": 10.0,
        "max": 18.0,
    },
    "fast": {
        "min": 6.0,
        "max": 10.0,
    },
    "normal": {
        "min": 2.5,
        "max": 5.5,
    },
    "slow": {
        "min": 0.5,
        "max": 2.0,
    },
}


def _profile_for_rank(
    rank: int,
    total_products: int,
) -> str:

    """
    Give the catalogue a believable demand distribution.

    For 20 products approximately:

        top 10%   -> very fast
        next 20%  -> fast
        middle    -> normal
        bottom    -> slow

    This is deliberately deterministic so the dashboard
    remains stable between runs.
    """

    if total_products <= 0:
        return "normal"

    percentile = rank / total_products

    if percentile <= 0.10:
        return "very_fast"

    if percentile <= 0.30:
        return "fast"

    if percentile <= 0.80:
        return "normal"

    return "slow"


def _safe_float(value, default=0.0):

    try:
        return float(value or 0)

    except Exception:
        return default


def _safe_int(value, default=0):

    try:
        return int(value)

    except Exception:
        return default


def generate_synthetic_orders(
    products: pd.DataFrame,
    days: int = 180,
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:

    """
    Generate realistic historical merchant transactions.

    Returns
    -------
    orders:
        order_id
        order_date
        status
        status_name
        total_amount
        source

    order_items:
        order_id
        product_id
        quantity
        product_name
        sku
        unit_price
        source

    The synthetic data is used only for demonstration/ML
    development and is never pushed to Salla.
    """

    # --------------------------------------------------------
    # Empty input protection
    # --------------------------------------------------------

    if products is None or products.empty:

        empty_orders = pd.DataFrame(
            columns=[
                "order_id",
                "order_date",
                "status",
                "status_name",
                "total_amount",
                "source",
            ]
        )

        empty_items = pd.DataFrame(
            columns=[
                "order_id",
                "product_id",
                "quantity",
                "product_name",
                "sku",
                "unit_price",
                "source",
            ]
        )

        return empty_orders, empty_items

    rng = random.Random(seed)

    # --------------------------------------------------------
    # Date range
    # --------------------------------------------------------

    end_date = date.today() - timedelta(days=1)

    start_date = (
        end_date
        - timedelta(days=max(days - 1, 0))
    )

    # --------------------------------------------------------
    # Build product profiles
    # --------------------------------------------------------

    product_profiles = []

    # Stable ordering is important.
    products_for_profiles = (
        products
        .copy()
        .reset_index(drop=True)
    )

    total_products = len(
        products_for_profiles
    )

    for index, product in products_for_profiles.iterrows():

        product_id = _safe_int(
            product.get("product_id"),
            0,
        )

        if not product_id:
            continue

        name = str(
            product.get(
                "name",
                "Product",
            )
        )

        sku = product.get("sku")

        price = _safe_float(
            product.get("price"),
            0.0,
        )

        # ----------------------------------------------------
        # Deterministic demand ranking
        #
        # The catalogue is assigned a business profile rather
        # than every product being randomly critical.
        # ----------------------------------------------------

        profile = _profile_for_rank(
            index,
            total_products,
        )

        profile_range = DEMAND_PROFILES[
            profile
        ]

        base_demand = rng.uniform(
            profile_range["min"],
            profile_range["max"],
        )

        # ----------------------------------------------------
        # Product behaviour
        # ----------------------------------------------------

        behaviour = rng.choices(
            [
                "stable",
                "growing",
                "declining",
                "volatile",
            ],
            weights=[
                55,
                20,
                15,
                10,
            ],
            k=1,
        )[0]

        if behaviour == "growing":
            trend_strength = rng.uniform(
                0.05,
                0.20,
            )

        elif behaviour == "declining":
            trend_strength = rng.uniform(
                -0.15,
                -0.04,
            )

        elif behaviour == "volatile":
            trend_strength = rng.uniform(
                -0.08,
                0.08,
            )

        else:
            trend_strength = rng.uniform(
                -0.03,
                0.03,
            )

        product_profiles.append(
            {
                "product_id": product_id,
                "name": name,
                "sku": sku,
                "price": price,
                "profile": profile,
                "base_demand": base_demand,
                "behaviour": behaviour,
                "trend_strength": trend_strength,
            }
        )

    # --------------------------------------------------------
    # Generate daily product demand
    # --------------------------------------------------------

    daily_product_demand = []

    for profile in product_profiles:

        for day_offset in range(days):

            current_date = (
                start_date
                + timedelta(days=day_offset)
            )

            progress = (
                day_offset
                / max(days - 1, 1)
            )

            # ------------------------------------------------
            # Trend
            # ------------------------------------------------

            trend_factor = (
                1.0
                + (
                    profile["trend_strength"]
                    * progress
                )
            )

            # ------------------------------------------------
            # Weekend effect
            # ------------------------------------------------

            if current_date.weekday() >= 5:

                weekend_factor = rng.uniform(
                    1.05,
                    1.20,
                )

            else:

                weekend_factor = 1.0

            # ------------------------------------------------
            # Small natural demand variation
            # ------------------------------------------------

            noise = rng.uniform(
                0.85,
                1.15,
            )

            # ------------------------------------------------
            # Occasional demand event
            #
            # Not too frequent. This gives the forecasting
            # layer something meaningful to detect.
            # ------------------------------------------------

            event_factor = 1.0

            if rng.random() < 0.025:

                event_factor = rng.uniform(
                    1.25,
                    1.70,
                )

            expected_demand = (
                profile["base_demand"]
                * trend_factor
                * weekend_factor
                * noise
                * event_factor
            )

            quantity = max(
                0,
                int(
                    round(
                        expected_demand
                    )
                ),
            )

            daily_product_demand.append(
                {
                    "date": current_date,
                    "product_id": profile[
                        "product_id"
                    ],
                    "quantity": quantity,
                }
            )

    demand_df = pd.DataFrame(
        daily_product_demand
    )

    # --------------------------------------------------------
    # Create multi-item orders
    # --------------------------------------------------------

    orders = []
    order_items = []

    next_order_id = 900000000

    product_lookup = {
        profile["product_id"]: profile
        for profile in product_profiles
    }

    for current_date, day_data in (
        demand_df
        .groupby("date")
    ):

        # ----------------------------------------------------
        # Build today's demand list
        # ----------------------------------------------------

        demand_records = day_data[
            day_data["quantity"] > 0
        ].to_dict("records")

        if not demand_records:
            continue

        # ----------------------------------------------------
        # Convert demand into realistic orders.
        #
        # Instead of one order per product/day, combine
        # products into multiple basket-style orders.
        # ----------------------------------------------------

        for record in demand_records:

            product_id = int(
                record["product_id"]
            )

            total_quantity = int(
                record["quantity"]
            )

            profile = product_lookup.get(
                product_id
            )

            if profile is None:
                continue

            remaining = total_quantity

            while remaining > 0:

                # Typical basket quantity
                quantity = min(
                    remaining,
                    rng.choices(
                        [1, 2, 3],
                        weights=[
                            70,
                            24,
                            6,
                        ],
                        k=1,
                    )[0],
                )

                order_id = (
                    next_order_id
                )

                next_order_id += 1

                unit_price = (
                    profile["price"]
                )

                # ------------------------------------------------
                # Slight price variation is avoided intentionally.
                # Merchant catalogue price remains authoritative.
                # ------------------------------------------------

                line_total = (
                    quantity
                    * unit_price
                )

                orders.append(
                    {
                        "order_id": order_id,
                        "order_date": current_date,
                        "status": "completed",
                        "status_name": "Completed",
                        "total_amount": round(
                            line_total,
                            2,
                        ),
                        "source": "synthetic",
                    }
                )

                order_items.append(
                    {
                        "order_id": order_id,
                        "product_id": product_id,
                        "quantity": quantity,
                        "product_name": profile[
                            "name"
                        ],
                        "sku": profile["sku"],
                        "unit_price": unit_price,
                        "source": "synthetic",
                    }
                )

                remaining -= quantity

    orders_df = pd.DataFrame(
        orders,
        columns=[
            "order_id",
            "order_date",
            "status",
            "status_name",
            "total_amount",
            "source",
        ],
    )

    order_items_df = pd.DataFrame(
        order_items,
        columns=[
            "order_id",
            "product_id",
            "quantity",
            "product_name",
            "sku",
            "unit_price",
            "source",
        ],
    )

    return (
        orders_df,
        order_items_df,
    )