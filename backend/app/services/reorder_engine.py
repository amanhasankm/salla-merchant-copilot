import pandas as pd


def calculate_reorder_quantity(
    current_inventory: float,
    forecast_daily_demand: float,
    planning_days: int = 14,
    safety_stock_days: int = 3,
) -> dict:
    """
    Calculate recommended reorder quantity.

    Formula:

    Planning demand
        = forecast_daily_demand * planning_days

    Safety stock
        = forecast_daily_demand * safety_stock_days

    Target stock
        = planning demand + safety stock

    Reorder quantity
        = target stock - current inventory
    """

    current_inventory = max(
        0.0,
        float(current_inventory),
    )

    forecast_daily_demand = max(
        0.0,
        float(forecast_daily_demand),
    )

    # -------------------------------------------------
    # Expected demand during planning period
    # -------------------------------------------------

    planning_demand = (
        forecast_daily_demand
        * planning_days
    )

    # -------------------------------------------------
    # Safety stock
    # -------------------------------------------------

    safety_stock = (
        forecast_daily_demand
        * safety_stock_days
    )

    # -------------------------------------------------
    # Target inventory
    # -------------------------------------------------

    target_stock = (
        planning_demand
        + safety_stock
    )

    # -------------------------------------------------
    # Reorder quantity
    # -------------------------------------------------

    reorder_quantity = max(
        0.0,
        target_stock
        - current_inventory,
    )

    return {
        "planning_days": planning_days,
        "safety_stock_days": safety_stock_days,
        "planning_demand": round(
            planning_demand,
            2,
        ),
        "safety_stock": round(
            safety_stock,
            2,
        ),
        "target_stock": round(
            target_stock,
            2,
        ),
        "recommended_reorder_quantity": int(
            round(reorder_quantity)
        ),
    }


def add_reorder_recommendations(
    report: pd.DataFrame,
    planning_days: int = 14,
    safety_stock_days: int = 3,
) -> pd.DataFrame:
    """
    Add reorder quantities to the merchant report.
    """

    report = report.copy()

    results = []

    for _, row in report.iterrows():

        result = calculate_reorder_quantity(
            current_inventory=row[
                "current_inventory"
            ],

            forecast_daily_demand=row[
                "forecast_daily_demand"
            ],

            planning_days=planning_days,

            safety_stock_days=safety_stock_days,
        )

        results.append(result)

    reorder_df = pd.DataFrame(
        results,
        index=report.index,
    )

    report[
        "planning_demand"
    ] = reorder_df[
        "planning_demand"
    ]

    report[
        "safety_stock"
    ] = reorder_df[
        "safety_stock"
    ]

    report[
        "target_stock"
    ] = reorder_df[
        "target_stock"
    ]

    report[
        "recommended_reorder_quantity"
    ] = reorder_df[
        "recommended_reorder_quantity"
    ]

    return report