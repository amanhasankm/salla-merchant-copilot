from __future__ import annotations

from typing import Any

import math
import pandas as pd


# ============================================================
# Configuration
# ============================================================

DEFAULT_FORECAST_DAYS = 7

# How many days of inventory we consider healthy.
HEALTHY_STOCK_DAYS = 14

# Products with this many days of stock are considered
# potential dead stock.
DEAD_STOCK_DAYS = 60

# Demand growth threshold.
DEMAND_GROWTH_THRESHOLD = 1.15

# Demand decline threshold.
DEMAND_DECLINE_THRESHOLD = 0.85


# ============================================================
# Helpers
# ============================================================

def _safe_float(value: Any, default: float = 0.0) -> float:
    """
    Safely convert a value to float.
    """

    if value is None:
        return default

    try:
        if pd.isna(value):
            return default

        return float(value)

    except (TypeError, ValueError):
        return default


def _clean_number(value: float) -> float:
    """
    Make numbers easier to send through JSON.
    """

    if not math.isfinite(value):
        return 0.0

    return round(value, 2)


def _product_name(row: pd.Series) -> str:
    name = row.get("name")

    if name is None or pd.isna(name):
        return f"Product {row.get('product_id', '')}"

    return str(name)


# ============================================================
# Stockout Risk
# ============================================================

def calculate_stockout_risk(
    current_inventory: float,
    average_daily_demand: float,
) -> dict[str, Any]:

    inventory = _safe_float(current_inventory)
    demand = _safe_float(average_daily_demand)

    if inventory <= 0:

        return {
            "risk": "critical",
            "days_remaining": 0.0,
            "message": "Product is currently out of stock.",
        }

    if demand <= 0:

        return {
            "risk": "none",
            "days_remaining": None,
            "message": "There is currently no measurable demand.",
        }

    days_remaining = inventory / demand

    if days_remaining <= 1:

        risk = "critical"
        message = (
            "Current stock may run out within 1 day."
        )

    elif days_remaining <= 3:

        risk = "high"
        message = (
            "Current stock may run out within 3 days."
        )

    elif days_remaining <= 7:

        risk = "medium"
        message = (
            "Inventory coverage is below 1 week."
        )

    else:

        risk = "low"
        message = (
            "Inventory coverage is currently healthy."
        )

    return {
        "risk": risk,
        "days_remaining": _clean_number(days_remaining),
        "message": message,
    }


# ============================================================
# Reorder Quantity
# ============================================================

def calculate_reorder_quantity(
    average_daily_demand: float,
    current_inventory: float,
    target_days: int = HEALTHY_STOCK_DAYS,
) -> int:

    demand = _safe_float(average_daily_demand)
    inventory = _safe_float(current_inventory)

    if demand <= 0:
        return 0

    target_stock = demand * target_days

    reorder_quantity = target_stock - inventory

    if reorder_quantity <= 0:
        return 0

    return int(math.ceil(reorder_quantity))


# ============================================================
# Demand Growth
# ============================================================

def detect_demand_growth(
    average_7_day: float,
    average_30_day: float,
) -> dict[str, Any]:

    recent = _safe_float(average_7_day)
    historical = _safe_float(average_30_day)

    if historical <= 0:

        return {
            "status": "unknown",
            "growth_percent": 0.0,
            "message": "Not enough historical demand.",
        }

    ratio = recent / historical

    growth_percent = (ratio - 1) * 100

    if ratio >= DEMAND_GROWTH_THRESHOLD:

        return {
            "status": "growing",
            "growth_percent": _clean_number(
                growth_percent
            ),
            "message": (
                f"Demand is up "
                f"{abs(_clean_number(growth_percent))}% "
                f"recently."
            ),
        }

    if ratio <= DEMAND_DECLINE_THRESHOLD:

        return {
            "status": "declining",
            "growth_percent": _clean_number(
                growth_percent
            ),
            "message": (
                f"Demand is down "
                f"{abs(_clean_number(growth_percent))}% "
                f"recently."
            ),
        }

    return {
        "status": "stable",
        "growth_percent": _clean_number(
            growth_percent
        ),
        "message": "Demand is relatively stable.",
    }


# ============================================================
# Dead Stock Detection
# ============================================================

def detect_dead_stock(
    current_inventory: float,
    average_daily_demand: float,
) -> dict[str, Any]:

    inventory = _safe_float(current_inventory)
    demand = _safe_float(average_daily_demand)

    if inventory <= 0:

        return {
            "is_dead_stock": False,
            "days_of_inventory": 0.0,
            "message": "No inventory available.",
        }

    if demand <= 0:

        return {
            "is_dead_stock": True,
            "days_of_inventory": None,
            "message": (
                "Inventory exists but there is "
                "no measurable demand."
            ),
        }

    days = inventory / demand

    is_dead_stock = days >= DEAD_STOCK_DAYS

    if is_dead_stock:

        message = (
            f"Approximately {round(days)} days "
            "of inventory remain at the current "
            "demand rate."
        )

    else:

        message = "Inventory is moving within a reasonable range."

    return {
        "is_dead_stock": is_dead_stock,
        "days_of_inventory": _clean_number(days),
        "message": message,
    }


# ============================================================
# Generate Product Decisions
# ============================================================

def generate_product_decision(
    row: pd.Series,
) -> dict[str, Any]:

    product_id = row.get("product_id")

    name = _product_name(row)

    average_daily_demand = _safe_float(
        row.get("average_daily_demand")
    )

    average_7_day = _safe_float(
        row.get("average_7_day")
    )

    average_30_day = _safe_float(
        row.get("average_30_day")
    )

    inventory_value = row.get(
        "current_inventory"
    )

    has_inventory = not (
        inventory_value is None
        or pd.isna(inventory_value)
    )

    current_inventory = (
        _safe_float(inventory_value)
        if has_inventory
        else None
    )

    # --------------------------------------------------------
    # Demand analysis
    # --------------------------------------------------------

    demand_analysis = detect_demand_growth(
        average_7_day=average_7_day,
        average_30_day=average_30_day,
    )

    # --------------------------------------------------------
    # Inventory analysis
    # --------------------------------------------------------

    if has_inventory:

        stockout = calculate_stockout_risk(
            current_inventory=current_inventory,
            average_daily_demand=average_daily_demand,
        )

        dead_stock = detect_dead_stock(
            current_inventory=current_inventory,
            average_daily_demand=average_daily_demand,
        )

        reorder_quantity = calculate_reorder_quantity(
            average_daily_demand=average_daily_demand,
            current_inventory=current_inventory,
        )

    else:

        stockout = {
            "risk": "unknown",
            "days_remaining": None,
            "message": (
                "Inventory data is currently unavailable."
            ),
        }

        dead_stock = {
            "is_dead_stock": False,
            "days_of_inventory": None,
            "message": "Inventory data unavailable.",
        }

        reorder_quantity = 0

    # --------------------------------------------------------
    # Determine primary action
    # --------------------------------------------------------

    action_type = "monitor"
    priority = "low"

    title = f"Monitor {name}"

    reason = (
        "No urgent action is currently required."
    )

    # --------------------------------------------------------
    # Priority 1: Stockout
    # --------------------------------------------------------

    if stockout["risk"] == "critical":

        action_type = "reorder"
        priority = "critical"

        title = f"Urgently reorder {name}"

        reason = (
            "Current inventory may run out within "
            "1 day based on recent demand."
        )

    elif stockout["risk"] == "high":

        action_type = "reorder"
        priority = "high"

        title = f"Reorder {name}"

        reason = (
            "Inventory coverage is below 3 days "
            "at the current demand rate."
        )

    elif stockout["risk"] == "medium":

        action_type = "reorder"
        priority = "medium"

        title = f"Plan a reorder for {name}"

        reason = (
            "Inventory coverage is below one week."
        )

    # --------------------------------------------------------
    # Priority 2: Dead stock
    # --------------------------------------------------------

    elif dead_stock["is_dead_stock"]:

        action_type = "reduce_inventory"
        priority = "medium"

        title = f"Reduce inventory of {name}"

        reason = (
            "This product is holding significantly "
            "more inventory than its current demand "
            "supports."
        )

    # --------------------------------------------------------
    # Priority 3: Growing demand
    # --------------------------------------------------------

    elif demand_analysis["status"] == "growing":

        action_type = "increase_stock"
        priority = "medium"

        title = f"Increase stock for {name}"

        reason = (
            "Recent demand is growing compared with "
            "the 30-day baseline."
        )

    # --------------------------------------------------------
    # Priority 4: Declining demand
    # --------------------------------------------------------

    elif demand_analysis["status"] == "declining":

        action_type = "promote"
        priority = "low"

        title = f"Consider promoting {name}"

        reason = (
            "Recent demand is below the 30-day "
            "baseline."
        )

    return {
        "product_id": product_id,
        "name": name,

        "action_type": action_type,
        "priority": priority,

        "title": title,
        "reason": reason,

        "recommended_reorder_quantity": (
            reorder_quantity
        ),

        "average_daily_demand": _clean_number(
            average_daily_demand
        ),

        "average_7_day": _clean_number(
            average_7_day
        ),

        "average_30_day": _clean_number(
            average_30_day
        ),

        "current_inventory": (
            _clean_number(current_inventory)
            if current_inventory is not None
            else None
        ),

        "days_remaining": (
            stockout["days_remaining"]
        ),

        "stockout_risk": stockout["risk"],

        "demand_status": (
            demand_analysis["status"]
        ),

        "demand_growth_percent": (
            demand_analysis["growth_percent"]
        ),

        "is_dead_stock": (
            dead_stock["is_dead_stock"]
        ),
    }


# ============================================================
# Generate All Merchant Actions
# ============================================================

def generate_merchant_actions(
    features: pd.DataFrame,
) -> list[dict[str, Any]]:

    if features is None or features.empty:

        return []

    actions: list[dict[str, Any]] = []

    for _, row in features.iterrows():

        decision = generate_product_decision(
            row
        )

        actions.append(
            decision
        )

    # --------------------------------------------------------
    # Sort by business importance
    # --------------------------------------------------------

    priority_order = {
        "critical": 0,
        "high": 1,
        "medium": 2,
        "low": 3,
    }

    actions.sort(
        key=lambda item: (
            priority_order.get(
                item["priority"],
                99,
            ),
            -(
                item.get(
                    "demand_growth_percent",
                    0,
                )
                or 0
            ),
        )
    )

    return actions


# ============================================================
# Dashboard Summary
# ============================================================

def build_decision_summary(
    actions: list[dict[str, Any]],
) -> dict[str, int]:

    return {
        "total_actions": len(actions),

        "critical": sum(
            1
            for action in actions
            if action["priority"] == "critical"
        ),

        "high": sum(
            1
            for action in actions
            if action["priority"] == "high"
        ),

        "medium": sum(
            1
            for action in actions
            if action["priority"] == "medium"
        ),

        "low": sum(
            1
            for action in actions
            if action["priority"] == "low"
        ),

        "reorder": sum(
            1
            for action in actions
            if action["action_type"] in {
                "reorder",
                "increase_stock",
            }
        ),

        "dead_stock": sum(
            1
            for action in actions
            if action["action_type"]
            == "reduce_inventory"
        ),

        "promotion": sum(
            1
            for action in actions
            if action["action_type"]
            == "promote"
        ),
    }