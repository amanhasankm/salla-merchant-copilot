import pandas as pd

from app.services.salla_inventory import (
    get_all_inventory_dataframe,
)

from app.services.salla_orders import (
    build_salla_demand_records,
)

from app.services.salla_data_adapter import (
    normalize_salla_demand,
)


# -----------------------------------------------------
# Build Salla merchant dataset
# -----------------------------------------------------

def build_salla_merchant_dataset(
    access_token: str,
    max_product_pages: int = 20,
    max_order_pages: int = 10,
    per_page: int = 50,
) -> tuple[pd.DataFrame, pd.DataFrame]:

    # -------------------------------------------------
    # 1. Fetch inventory
    # -------------------------------------------------

    inventory_df = get_all_inventory_dataframe(
        access_token=access_token,
        max_pages=max_product_pages,
        per_page=per_page,
    )

    # -------------------------------------------------
    # 2. Fetch demand
    # -------------------------------------------------

    demand_records = (
        build_salla_demand_records(
            access_token=access_token,
            max_pages=max_order_pages,
            per_page=per_page,
        )
    )

    demand_df = normalize_salla_demand(
        demand_records
    )

    return (
        inventory_df,
        demand_df,
    )


# -----------------------------------------------------
# Create product-level merchant dataset
# -----------------------------------------------------

def combine_inventory_and_demand(
    inventory_df: pd.DataFrame,
    demand_df: pd.DataFrame,
) -> pd.DataFrame:

    result = inventory_df.copy()

    # -------------------------------------------------
    # No demand available
    # -------------------------------------------------

    if demand_df.empty:

        result["total_historical_demand"] = 0.0

        result["days_with_sales"] = 0

        result["average_daily_demand"] = 0.0

        return result

    # -------------------------------------------------
    # Aggregate demand by product
    # -------------------------------------------------

    demand_summary = (
        demand_df
        .groupby(
            "product_id",
            as_index=False,
        )
        .agg(
            total_historical_demand=(
                "quantity",
                "sum",
            ),

            days_with_sales=(
                "date",
                "nunique",
            ),

            first_sale_date=(
                "date",
                "min",
            ),

            last_sale_date=(
                "date",
                "max",
            ),
        )
    )

    # -------------------------------------------------
    # Calculate simple historical average
    # -------------------------------------------------

    demand_summary[
        "average_daily_demand"
    ] = (
        demand_summary[
            "total_historical_demand"
        ]
        /
        demand_summary[
            "days_with_sales"
        ].replace(
            0,
            1,
        )
    )

    # -------------------------------------------------
    # Merge inventory + demand
    # -------------------------------------------------

    result = result.merge(
        demand_summary,
        on="product_id",
        how="left",
    )

    # -------------------------------------------------
    # Fill products without sales
    # -------------------------------------------------

    result[
        "total_historical_demand"
    ] = result[
        "total_historical_demand"
    ].fillna(0)

    result[
        "days_with_sales"
    ] = result[
        "days_with_sales"
    ].fillna(0)

    result[
        "average_daily_demand"
    ] = result[
        "average_daily_demand"
    ].fillna(0)

    return result


# -----------------------------------------------------
# Build complete Salla merchant report input
# -----------------------------------------------------

def build_salla_report_input(
    access_token: str,
    max_product_pages: int = 20,
    max_order_pages: int = 10,
    per_page: int = 50,
) -> pd.DataFrame:

    inventory_df, demand_df = (
        build_salla_merchant_dataset(
            access_token=access_token,
            max_product_pages=max_product_pages,
            max_order_pages=max_order_pages,
            per_page=per_page,
        )
    )

    merchant_df = (
        combine_inventory_and_demand(
            inventory_df=inventory_df,
            demand_df=demand_df,
        )
    )

    return merchant_df