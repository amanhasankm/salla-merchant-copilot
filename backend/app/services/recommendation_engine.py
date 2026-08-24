import pandas as pd


def generate_recommendation(row: pd.Series) -> dict:
    """
    Generate an explainable merchant action
    from risk, forecast, inventory and demand trend.
    """

    risk = row["risk"]

    current_inventory = float(
        row["current_inventory"]
    )

    forecast_daily_demand = float(
        row["forecast_daily_demand"]
    )

    forecast_7d_demand = float(
        row["forecast_7d_demand"]
    )

    predicted_days_remaining = (
        row["predicted_days_remaining"]
    )

    demand_acceleration = float(
        row["demand_acceleration"]
    )

    # -------------------------------------------------
    # Inventory coverage
    # -------------------------------------------------

    if forecast_7d_demand > 0:

        inventory_coverage_ratio = (
            current_inventory
            / forecast_7d_demand
        )

    else:

        inventory_coverage_ratio = float("inf")

    # -------------------------------------------------
    # Determine action
    # -------------------------------------------------

    if risk == "CRITICAL":

        action = "REORDER IMMEDIATELY"
        urgency = "CRITICAL"

    elif risk == "HIGH":

        action = "REORDER SOON"
        urgency = "HIGH"

    elif (
        predicted_days_remaining is not None
        and predicted_days_remaining < 14
    ):

        action = "PLAN REPLENISHMENT"
        urgency = "MEDIUM"

    elif (
        inventory_coverage_ratio < 2
    ):

        action = "MONITOR INVENTORY"
        urgency = "MEDIUM"

    else:

        action = "NO IMMEDIATE ACTION"
        urgency = "LOW"

    # -------------------------------------------------
    # Build explanation
    # -------------------------------------------------

    reasons = []

    if current_inventory <= 50:

        reasons.append(
            f"Only {current_inventory:.0f} units "
            "are currently available."
        )

    if (
        predicted_days_remaining is not None
        and predicted_days_remaining <= 7
    ):

        reasons.append(
            "Current inventory is expected to "
            f"last only about "
            f"{predicted_days_remaining:.1f} days."
        )

    if forecast_7d_demand > current_inventory:

        shortage = (
            forecast_7d_demand
            - current_inventory
        )

        reasons.append(
            f"Forecast demand exceeds current "
            f"inventory by approximately "
            f"{shortage:.0f} units over the "
            "next 7 days."
        )

    if demand_acceleration > 0.10:

        reasons.append(
            "Recent demand is accelerating "
            "significantly."
        )

    elif demand_acceleration < -0.20:

        reasons.append(
            "Recent demand is declining."
        )

    if not reasons:

        reasons.append(
            "Current inventory appears "
            "sufficient relative to forecast demand."
        )

    # -------------------------------------------------
    # Inventory coverage
    # -------------------------------------------------

    if inventory_coverage_ratio == float("inf"):

        coverage = None

    else:

        coverage = round(
            inventory_coverage_ratio,
            2,
        )

    return {
        "action": action,
        "urgency": urgency,
        "inventory_coverage_ratio": coverage,
        "reasons": reasons,
    }


def add_recommendations(
    report: pd.DataFrame,
) -> pd.DataFrame:
    """
    Add merchant recommendations to the
    complete forecasting report.
    """

    report = report.copy()

    recommendations = report.apply(
        generate_recommendation,
        axis=1,
    )

    recommendation_df = pd.DataFrame(
        recommendations.tolist(),
        index=report.index,
    )

    report[
        "recommended_action"
    ] = recommendation_df[
        "action"
    ]

    report[
        "recommendation_urgency"
    ] = recommendation_df[
        "urgency"
    ]

    report[
        "inventory_coverage_ratio"
    ] = recommendation_df[
        "inventory_coverage_ratio"
    ]

    report[
        "recommendation_reasons"
    ] = recommendation_df[
        "reasons"
    ]

    return report