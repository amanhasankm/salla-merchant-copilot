from __future__ import annotations

import pandas as pd

from app.services.salla_ml_adapter import build_salla_ml_data
from app.services.synthetic_orders import generate_synthetic_orders


# ============================================================
# IBRAHIM AL QURASHI DEMO CATALOGUE
# ============================================================
#
# The connected Salla product IDs/SKUs remain authoritative.
# Only the DISPLAY name/category/price are adapted for the
# demo experience.
#
# This is demo data only and is never written back to Salla.
# ============================================================

DEMO_PRODUCTS = [
    {
        "name": "Oud Royal Eau de Parfum",
        "category": "Perfumes",
        "price": 289.0,
    },
    {
        "name": "Musk Al Tahara",
        "category": "Musk",
        "price": 149.0,
    },
    {
        "name": "Royal Oud Collection",
        "category": "Oud",
        "price": 349.0,
    },
    {
        "name": "White Musk Eau de Parfum",
        "category": "Musk",
        "price": 229.0,
    },
    {
        "name": "Luxury Oud Spray",
        "category": "Oud",
        "price": 319.0,
    },
    {
        "name": "Amber Nights",
        "category": "Perfumes",
        "price": 259.0,
    },
    {
        "name": "Rose Oud",
        "category": "Perfumes",
        "price": 279.0,
    },
    {
        "name": "Bakhoor Royal",
        "category": "Bakhoor",
        "price": 119.0,
    },
    {
        "name": "Oud Gift Set",
        "category": "Gift Sets",
        "price": 399.0,
    },
    {
        "name": "Musk Collection",
        "category": "Musk",
        "price": 199.0,
    },
    {
        "name": "Arabian Nights",
        "category": "Perfumes",
        "price": 289.0,
    },
    {
        "name": "Premium Oud",
        "category": "Oud",
        "price": 429.0,
    },
    {
        "name": "Sandalwood Mist",
        "category": "Home Fragrance",
        "price": 139.0,
    },
    {
        "name": "Luxury Bakhoor Set",
        "category": "Bakhoor",
        "price": 179.0,
    },
    {
        "name": "Signature Fragrance",
        "category": "Perfumes",
        "price": 299.0,
    },
    {
        "name": "Velvet Musk",
        "category": "Musk",
        "price": 219.0,
    },
    {
        "name": "Oud & Amber Gift Box",
        "category": "Gift Sets",
        "price": 449.0,
    },
    {
        "name": "Home Scent Collection",
        "category": "Home Fragrance",
        "price": 169.0,
    },
    {
        "name": "Rose & Musk",
        "category": "Perfumes",
        "price": 239.0,
    },
    {
        "name": "Classic Arabian Oud",
        "category": "Oud",
        "price": 329.0,
    },
]


# ============================================================
# HELPERS
# ============================================================

def _safe_float(value, default: float = 0.0) -> float:
    try:
        if value is None or pd.isna(value):
            return default

        return float(value)

    except Exception:
        return default


def _safe_int(value, default: int = 0) -> int:
    try:
        if value is None or pd.isna(value):
            return default

        return int(float(value))

    except Exception:
        return default


# ============================================================
# ADAPT REAL SALLA PRODUCTS FOR THE IBRAQ DEMO
# ============================================================

def _apply_demo_catalogue(
    products: pd.DataFrame,
) -> pd.DataFrame:

    if products is None or products.empty:
        return products.copy()

    products = products.copy().reset_index(drop=True)

    # Preserve original Salla name.
    if "name" in products.columns:
        products["salla_name"] = (
            products["name"].astype(str)
        )
    else:
        products["salla_name"] = ""

    for index in range(len(products)):

        demo = DEMO_PRODUCTS[
            index % len(DEMO_PRODUCTS)
        ]

        products.loc[index, "name"] = demo["name"]

        products.loc[index, "category"] = (
            demo["category"]
        )

        existing_price = _safe_float(
            products.loc[index, "price"]
            if "price" in products.columns
            else 0
        )

        # Keep the real Salla price if it exists.
        # Otherwise use the demo catalogue price.
        if existing_price > 0:
            products.loc[index, "price"] = (
                existing_price
            )
        else:
            products.loc[index, "price"] = (
                demo["price"]
            )

    return products


# ============================================================
# DEMO INVENTORY
# ============================================================

def _build_demo_inventory(
    products: pd.DataFrame,
    synthetic_order_items: pd.DataFrame,
    synthetic_days: int = 180,
) -> pd.DataFrame:

    """
    Build a realistic inventory snapshot.

    Target distribution:

        ~10%  urgent
        ~15%  watch
        ~20%  moderate
        ~55%  healthy

    This deliberately avoids making the whole store look broken.
    """

    if products is None or products.empty:
        return pd.DataFrame(
            columns=[
                "product_id",
                "quantity",
                "date",
            ]
        )

    catalogue = products[
        ["product_id"]
    ].copy()

    # --------------------------------------------------------
    # Calculate synthetic daily demand
    # --------------------------------------------------------

    if (
        synthetic_order_items is not None
        and not synthetic_order_items.empty
    ):

        demand = (
            synthetic_order_items
            .groupby("product_id")["quantity"]
            .sum()
            .reset_index()
        )

        demand["daily_demand"] = (
            demand["quantity"]
            / max(synthetic_days, 1)
        )

    else:

        demand = pd.DataFrame(
            columns=[
                "product_id",
                "daily_demand",
            ]
        )

    catalogue = catalogue.merge(
        demand[
            [
                "product_id",
                "daily_demand",
            ]
        ],
        on="product_id",
        how="left",
    )

    catalogue["daily_demand"] = (
        pd.to_numeric(
            catalogue["daily_demand"],
            errors="coerce",
        )
        .fillna(0.0)
    )

    inventory_rows = []

    # --------------------------------------------------------
    # Stable inventory profile
    # --------------------------------------------------------

    for index, product in catalogue.iterrows():

        product_id = _safe_int(
            product["product_id"]
        )

        daily_demand = max(
            float(product["daily_demand"]),
            0.25,
        )

        # ----------------------------------------------------
        # Deliberately create a realistic store distribution.
        #
        # First few products:
        #   action-worthy
        #
        # Middle:
        #   healthy but worth monitoring
        #
        # Remaining:
        #   healthy inventory
        # ----------------------------------------------------

        if index == 0:
            target_days = 6

        elif index == 1:
            target_days = 8

        elif index == 2:
            target_days = 11

        elif index == 3:
            target_days = 13

        elif index == 4:
            target_days = 16

        elif index in {5, 6, 7}:
            target_days = 20 + (index % 4)

        else:
            target_days = (
                28
                + ((index * 7) % 18)
            )

        quantity = int(
            round(
                daily_demand
                * target_days
            )
        )

        quantity = max(
            quantity,
            5,
        )

        inventory_rows.append(
            {
                "product_id": product_id,
                "quantity": quantity,
                "date": pd.Timestamp.today().normalize(),
            }
        )

    return pd.DataFrame(
        inventory_rows
    )


# ============================================================
# MAIN DATA BUILDER
# ============================================================

def build_merchant_demo_data(
    access_token: str | None = None,
    max_pages: int = 20,
    per_page: int = 50,
    synthetic_days: int = 180,
) -> dict[str, pd.DataFrame]:

    """
    Build the complete merchant demo dataset.

    Connected mode:
        - Uses Salla product IDs/SKUs/product information
        - Fetches available Salla orders
        - Adds synthetic historical demand
        - Generates demo inventory

    Public demo mode:
        - Does NOT require a Salla access token
        - Uses the built-in demo catalogue
        - Generates synthetic historical demand
        - Generates demo inventory

    Synthetic data is never written back to Salla.
    """

    print(
        "Loading Ibrahim Al Qurashi merchant data..."
    )

    # ========================================================
    # 1. LOAD BASE DATA
    # ========================================================

    if access_token:
        # ----------------------------------------------------
        # CONNECTED SALLA MODE
        # ----------------------------------------------------

        print(
            "Salla access token found."
        )

        print(
            "Fetching Salla products..."
        )

        salla_data = build_salla_ml_data(
            access_token=access_token,
            max_pages=max_pages,
            per_page=per_page,
        )

        products = salla_data[
            "products"
        ].copy()

        real_orders = salla_data[
            "orders"
        ].copy()

        real_order_items = salla_data[
            "order_items"
        ].copy()

        # Apply the demo presentation layer while
        # preserving the connected Salla IDs/SKUs.
        products = _apply_demo_catalogue(
            products
        )

        mode = "salla"

    else:
        # ----------------------------------------------------
        # PUBLIC DEMO MODE
        # ----------------------------------------------------

        print(
            "No Salla access token found."
        )

        print(
            "Running public demo mode..."
        )

        # Create a completely synthetic product catalogue.
        products = pd.DataFrame(
            DEMO_PRODUCTS
        ).copy()

        # Give demo products stable IDs/SKUs so the
        # rest of the analytics pipeline can operate
        # exactly like connected mode.
        products["product_id"] = [
            1000000001 + i
            for i in range(len(products))
        ]

        products["sku"] = [
            f"DEMO-{i + 1:04d}"
            for i in range(len(products))
        ]

        products["status"] = "sale"

        products["is_available"] = True

        # Keep the expected column ordering.
        products = products[
            [
                "product_id",
                "name",
                "category",
                "price",
                "sku",
                "status",
                "is_available",
            ]
        ]

        real_orders = pd.DataFrame()

        real_order_items = pd.DataFrame()

        mode = "demo"

    # ========================================================
    # 2. GENERATE HISTORICAL SALES
    # ========================================================

    print(
        f"Generating {synthetic_days} days "
        "of Ibrahim Al Qurashi sales history..."
    )

    (
        synthetic_orders,
        synthetic_order_items,
    ) = generate_synthetic_orders(
        products=products,
        days=synthetic_days,
        seed=42,
    )

    # ========================================================
    # 3. SOURCE LABELS
    # ========================================================

    if not real_orders.empty:

        real_orders = real_orders.copy()

        real_orders["source"] = "salla"

    if not real_order_items.empty:

        real_order_items = (
            real_order_items.copy()
        )

        real_order_items["source"] = "salla"

    if not synthetic_orders.empty:

        synthetic_orders = (
            synthetic_orders.copy()
        )

        synthetic_orders["source"] = "synthetic"

    if not synthetic_order_items.empty:

        synthetic_order_items = (
            synthetic_order_items.copy()
        )

        synthetic_order_items["source"] = (
            "synthetic"
        )

    # ========================================================
    # 4. COMBINE ORDERS
    # ========================================================

    orders = pd.concat(
        [
            real_orders,
            synthetic_orders,
        ],
        ignore_index=True,
    )

    order_items = pd.concat(
        [
            real_order_items,
            synthetic_order_items,
        ],
        ignore_index=True,
    )

    # ========================================================
    # 5. NORMALIZE DATES
    # ========================================================

    if not orders.empty:

        if "order_date" in orders.columns:

            orders["order_date"] = (
                pd.to_datetime(
                    orders["order_date"],
                    errors="coerce",
                )
            )

        orders = (
            orders
            .sort_values(
                "order_date"
            )
            .reset_index(drop=True)
        )

    if not order_items.empty:

        order_items = (
            order_items
            .reset_index(drop=True)
        )

    # ========================================================
    # 6. DEMO INVENTORY
    # ========================================================

    print(
        "Generating realistic Ibrahim Al Qurashi "
        "inventory..."
    )

    inventory = _build_demo_inventory(
        products=products,
        synthetic_order_items=(
            synthetic_order_items
        ),
        synthetic_days=synthetic_days,
    )

    # ========================================================
    # 7. SUMMARY
    # ========================================================

    print()
    print("=" * 55)
    print("IBRAHIM AL QURASHI DEMO DATA")
    print("=" * 55)

    print(
        "Mode:",
        mode,
    )

    print(
        "Products:",
        len(products),
    )

    print(
        "Real orders:",
        len(real_orders),
    )

    print(
        "Synthetic orders:",
        len(synthetic_orders),
    )

    print(
        "Combined orders:",
        len(orders),
    )

    print(
        "Real order items:",
        len(real_order_items),
    )

    print(
        "Synthetic order items:",
        len(synthetic_order_items),
    )

    print(
        "Inventory rows:",
        len(inventory),
    )

    print("=" * 55)

    return {
        "products": products,
        "orders": orders,
        "order_items": order_items,
        "inventory": inventory,

        "real_orders": real_orders,
        "real_order_items": real_order_items,

        "synthetic_orders": synthetic_orders,
        "synthetic_order_items": synthetic_order_items,

        "mode": mode,
    }