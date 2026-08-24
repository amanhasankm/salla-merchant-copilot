import pandas as pd


# -----------------------------------------------------
# Salla Products → internal product DataFrame
# -----------------------------------------------------

def normalize_salla_products(
    products_response: dict,
) -> pd.DataFrame:

    products = products_response.get(
        "data",
        [],
    )

    if not isinstance(products, list):
        products = []

    rows = []

    for product in products:

        product_id = product.get("id")

        if not product_id:
            continue

        price = product.get("price")

        # Salla may return price as an object
        if isinstance(price, dict):
            price = (
                price.get("amount")
                or price.get("value")
                or 0
            )

        try:
            price = float(price or 0)
        except Exception:
            price = 0.0

        quantity = (
            product.get("quantity")
            or 0
        )

        try:
            quantity = float(quantity)
        except Exception:
            quantity = 0.0

        rows.append(
            {
                "product_id": int(product_id),
                "name": product.get(
                    "name",
                    "Unknown Product",
                ),
                "sku": product.get(
                    "sku"
                ),
                "price": price,
                "quantity": quantity,
                "status": product.get(
                    "status"
                ),
                "type": product.get(
                    "type"
                ),
            }
        )

    return pd.DataFrame(rows)


# -----------------------------------------------------
# Salla Demand Records → daily demand DataFrame
# -----------------------------------------------------

def normalize_salla_demand(
    demand_records: list[dict],
) -> pd.DataFrame:

    if not demand_records:

        return pd.DataFrame(
            columns=[
                "date",
                "product_id",
                "quantity",
            ]
        )

    df = pd.DataFrame(
        demand_records
    )

    required_columns = [
        "date",
        "product_id",
        "quantity",
    ]

    for column in required_columns:

        if column not in df.columns:

            df[column] = None

    df["date"] = pd.to_datetime(
        df["date"],
        errors="coerce",
    )

    df["product_id"] = pd.to_numeric(
        df["product_id"],
        errors="coerce",
    )

    df["quantity"] = pd.to_numeric(
        df["quantity"],
        errors="coerce",
    ).fillna(0)

    df = df.dropna(
        subset=[
            "date",
            "product_id",
        ]
    )

    df["product_id"] = (
        df["product_id"]
        .astype(int)
    )

    # -------------------------------------------------
    # Aggregate multiple order items for the same
    # product on the same day.
    # -------------------------------------------------

    daily_demand = (
        df.groupby(
            [
                "product_id",
                "date",
            ],
            as_index=False,
        )["quantity"]
        .sum()
        .sort_values(
            [
                "product_id",
                "date",
            ]
        )
    )

    return daily_demand


# -----------------------------------------------------
# Build daily demand for ONE product
# -----------------------------------------------------

def get_product_daily_demand(
    demand_records: list[dict],
    product_id: int,
) -> pd.DataFrame:

    daily_demand = (
        normalize_salla_demand(
            demand_records
        )
    )

    if daily_demand.empty:

        return pd.DataFrame(
            columns=[
                "date",
                "quantity",
            ]
        )

    result = daily_demand[
        daily_demand["product_id"]
        == int(product_id)
    ].copy()

    result = result[
        [
            "date",
            "quantity",
        ]
    ]

    return result.reset_index(
        drop=True
    )