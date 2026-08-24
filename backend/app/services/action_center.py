from __future__ import annotations

import pandas as pd


def _action(priority, action_type, title, reason, recommendation, product, days, demand, inventory, quantity=0, discount=0, offer_type="MONITOR"):
    return {
        "priority": priority,
        "type": action_type,
        "action_type": action_type,
        "title": title,
        "reason": reason,
        "recommendation": recommendation,
        "product_id": int(product.get("product_id", 0)),
        "product_name": str(product.get("name", "Product")),
        "days_remaining": round(float(days), 1),
        "daily_demand": round(float(demand), 2),
        "current_inventory": round(float(inventory), 1),
        "recommended_quantity": int(max(quantity, 0)),
        "recommended_discount": int(max(discount, 0)),
        "discount_percentage": int(max(discount, 0)),
        "offer_type": offer_type,
        "price": round(float(product.get("price", 0) or 0), 2),
        "last_7_day_demand": round(float(product.get("last_7_day_demand", 0) or 0), 2),
        "demand_growth_percent": round(float(product.get("demand_change_pct", 0) or 0), 1),
    }


def build_action_center(features: pd.DataFrame, max_actions: int = 12) -> list[dict]:
    if features is None or features.empty:
        return []

    actions: list[dict] = []
    for _, p in features.iterrows():
        demand = float(p.get("average_daily_demand", 0) or 0)
        inventory = float(p.get("current_inventory", 0) or 0)
        days = float(p.get("days_of_inventory", 0) or 0)
        demo = str(p.get("demo_scenario", "") or "").lower()
        hint = str(p.get("demo_action_hint", "") or "").upper()
        name = str(p.get("name", "Product"))

        # 1. TRUE emergency / stockout
        if days <= 0.1 or inventory <= 0 or demo == "stockout":
            qty = max(round(demand * 30), 1)
            actions.append(_action(
                "critical", "stockout", f"URGENT: Reorder {name}",
                f"The product is out of stock or effectively at zero inventory while demand is around {demand:.1f} units/day.",
                f"Replenish approximately {qty} units immediately. Do not discount until availability is secured.",
                p, days, demand, inventory, qty, 0, "REORDER",
            ))
            continue

        # 2. Critical < 1 day
        if days < 1 or demo == "critical_stock":
            qty = max(round(demand * 30), 1)
            actions.append(_action(
                "critical", "critical_stock", f"Reorder {name} now",
                f"Only {days:.1f} days of stock remain at the current sales rate.",
                f"Replenish around {qty} units immediately and avoid promotional discounting until stock is protected.",
                p, days, demand, inventory, qty, 0, "REORDER",
            ))
            continue

        # 3. Low stock
        if days < 3 or demo == "low_stock":
            qty = max(round(demand * 30), 1)
            actions.append(_action(
                "warning", "low_stock", f"Plan restock for {name}",
                f"Approximately {days:.1f} days of inventory remain.",
                f"Plan replenishment of around {qty} units before stock becomes critical.",
                p, days, demand, inventory, qty, 0, "REORDER",
            ))
            continue

        # 4. Demand spike
        if demo == "demand_spike" or hint == "PROTECT_STOCK":
            qty = max(round(demand * 14), 1)
            actions.append(_action(
                "warning", "demand_spike", f"Demand spike: {name}",
                f"Demand is unusually strong at around {demand:.1f} units/day and stock coverage is limited.",
                f"Protect availability and consider replenishing around {qty} units. Avoid aggressive discounts while demand is rising.",
                p, days, demand, inventory, qty, 0, "PROTECT_STOCK",
            ))
            continue

        # 5. No sales / dead stock
        if demo == "no_sales" or demand <= 0.05:
            discount = 25
            actions.append(_action(
                "warning", "no_sales", f"Clear dead stock: {name}",
                f"There is inventory available but almost no observed demand.",
                f"Test a {discount}% clearance offer, bundle it with a best seller, or move it into a gift/seasonal campaign.",
                p, days, demand, inventory, 0, discount, "CLEARANCE",
            ))
            continue

        # 6. Overstock
        if demo == "overstock" or days >= 60:
            discount = 20 if days >= 120 else 15 if days >= 90 else 10
            offer = "CLEARANCE" if days >= 120 else "PROMOTION"
            actions.append(_action(
                "warning", "overstock", f"Reduce excess stock: {name}",
                f"Current inventory represents approximately {days:.0f} days of demand.",
                f"Consider a {discount}% limited-time {"clearance" if offer == "CLEARANCE" else "promotion"}, bundle it with a strong seller, or use free shipping to accelerate sell-through.",
                p, days, demand, inventory, 0, discount, offer,
            ))
            continue

        # 7. Demand decline
        if demo == "demand_decline":
            actions.append(_action(
                "warning", "demand_decline", f"Recover demand for {name}",
                f"Sales momentum has softened; current demand is around {demand:.1f} units/day.",
                "Test a 10–15% limited-time offer, refresh product placement, bundle with a stronger seller, or target previous buyers.",
                p, days, demand, inventory, 0, 10, "DEMAND_RECOVERY",
            ))
            continue

        # 8. Promotion opportunity / slow moving
        if demo in {"promotion", "slow_moving"} or (demand <= 2 and days >= 30):
            discount = 15 if days >= 60 else 10
            actions.append(_action(
                "warning", "promote", f"Promote {name}",
                f"Sales are relatively slow at around {demand:.1f} units/day with {days:.0f} days of stock.",
                f"Consider a {discount}% limited-time discount, bundle offer, cross-sell placement, or social campaign instead of replenishing.",
                p, days, demand, inventory, 0, discount, "PROMOTION",
            ))
            continue

        # 9. Best seller / strong seller
        if demo in {"best_seller", "strong_seller"} or demand >= 8:
            actions.append(_action(
                "info", "keep_stocked", f"Protect best seller: {name}",
                f"This product is selling around {demand:.1f} units/day.",
                "Keep this product well stocked, feature it in campaigns, and consider using it as the anchor product for bundles.",
                p, days, demand, inventory, 0, 0, "KEEP_STOCKED",
            ))

    priority = {"critical": 0, "warning": 1, "info": 2}
    actions.sort(key=lambda a: (priority.get(a["priority"], 99), a.get("days_remaining", 999), -a.get("daily_demand", 0)))
    return actions[:max_actions]


def build_decision_summary(actions: list[dict]) -> dict[str, int]:
    return {
        "total_actions": len(actions),
        "critical": sum(a.get("priority") == "critical" for a in actions),
        "warning": sum(a.get("priority") == "warning" for a in actions),
        "info": sum(a.get("priority") == "info" for a in actions),
        "reorder": sum(a.get("type") in {"stockout", "critical_stock", "low_stock"} for a in actions),
        "promotion": sum(a.get("type") in {"promote", "overstock", "no_sales", "demand_decline"} for a in actions),
    }
