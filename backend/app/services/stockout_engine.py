from typing import Dict


def classify_stockout_risk(
    days_remaining: float,
) -> str:
    """
    Classify stockout risk based on estimated
    inventory runway.
    """

    if days_remaining <= 2:
        return "CRITICAL"

    if days_remaining <= 7:
        return "HIGH"

    if days_remaining <= 14:
        return "MEDIUM"

    return "LOW"


def calculate_stockout_risk(
    current_inventory: float,
    avg_7d_demand: float,
    avg_30d_demand: float,
    unit_price: float = 0,
) -> Dict:
    """
    Calculate stockout risk using:

    - Current inventory
    - Recent 7-day demand
    - Historical 30-day demand
    - Demand acceleration
    - Inventory value
    - Urgency
    - Overall priority
    """

    # =====================================================
    # 1. STOCKOUT RUNWAY
    # =====================================================

    if avg_7d_demand > 0:

        days_7d = (
            current_inventory
            / avg_7d_demand
        )

    else:

        days_7d = float("inf")


    if avg_30d_demand > 0:

        days_30d = (
            current_inventory
            / avg_30d_demand
        )

    else:

        days_30d = float("inf")


    # =====================================================
    # 2. DEMAND ACCELERATION
    # =====================================================

    if avg_30d_demand > 0:

        demand_acceleration = (
            avg_7d_demand
            / avg_30d_demand
        ) - 1

    else:

        demand_acceleration = 0


    # =====================================================
    # 3. INVENTORY VALUE
    # =====================================================

    inventory_value = (
        current_inventory
        * unit_price
    )


    # =====================================================
    # 4. RISK CLASSIFICATION
    # =====================================================

    risk = classify_stockout_risk(
        days_7d
    )


    # =====================================================
    # 5. URGENCY SCORE
    #
    # Fewer days remaining = higher score.
    #
    # Example:
    #
    # 1 day  -> 100
    # 2 days -> 50
    # 5 days -> 20
    # 10 days -> 10
    #
    # Capped at 100.
    # =====================================================

    if days_7d == float("inf"):

        urgency_score = 0

    else:

        urgency_score = min(
            100,
            100 / max(days_7d, 0.1),
        )


    # =====================================================
    # 6. DEMAND ACCELERATION SCORE
    #
    # Positive acceleration increases the score.
    # Negative acceleration contributes 0.
    # =====================================================

    acceleration_score = max(
        0,
        min(
            100,
            demand_acceleration * 100,
        ),
    )


    # =====================================================
    # 7. OVERALL PRIORITY SCORE
    #
    # Stockout urgency is more important than acceleration.
    # =====================================================

    priority_score = (
        urgency_score * 0.70
        + acceleration_score * 0.30
    )


    # =====================================================
    # 8. RETURN RESULT
    # =====================================================

    return {
        "current_inventory": round(
            current_inventory,
            2,
        ),

        "avg_7d_demand": round(
            avg_7d_demand,
            2,
        ),

        "avg_30d_demand": round(
            avg_30d_demand,
            2,
        ),

        "estimated_days_7d": (
            round(days_7d, 2)
            if days_7d != float("inf")
            else float("inf")
        ),

        "estimated_days_30d": (
            round(days_30d, 2)
            if days_30d != float("inf")
            else float("inf")
        ),

        # We use recent demand as the conservative
        # baseline for the current version.
        "estimated_days_remaining": (
            round(days_7d, 2)
            if days_7d != float("inf")
            else float("inf")
        ),

        "demand_acceleration": round(
            demand_acceleration,
            4,
        ),

        "inventory_value": round(
            inventory_value,
            2,
        ),

        "urgency_score": round(
            urgency_score,
            2,
        ),

        "acceleration_score": round(
            acceleration_score,
            2,
        ),

        "priority_score": round(
            priority_score,
            2,
        ),

        "risk": risk,
    }