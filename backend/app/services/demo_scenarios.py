from __future__ import annotations

import pandas as pd

SCENARIOS = {
    "healthy": "Healthy Store",
    "mixed": "Mixed Demo — All Key Cases",
    "critical_stock": "Critical Stock",
    "slow_moving": "Slow Moving",
    "overstock": "Overstock",
    "best_sellers": "Best Sellers",
    "demand_spike": "Demand Spike",
    "demand_decline": "Demand Decline",
    "stockout": "Stockout",
    "promotion": "Promotion Opportunity",
}


def apply_demo_scenario(features: pd.DataFrame, scenario: str = "mixed") -> pd.DataFrame:
    """Apply deterministic, in-memory demo conditions. Never writes to Salla."""
    if features is None or features.empty:
        return features

    scenario = str(scenario or "mixed").strip().lower()
    if scenario not in SCENARIOS:
        scenario = "mixed"

    df = features.copy().reset_index(drop=True)
    for col in [
        "average_daily_demand", "forecast_daily_demand",
        "forecast_7_day_demand", "current_inventory", "days_of_inventory",
    ]:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    for col in ["demo_scenario", "demo_action_hint"]:
        if col not in df.columns:
            df[col] = ""

    # Stable baseline: enough stock to make the scenario changes obvious.
    for i in range(len(df)):
        demand = max(float(df.at[i, "average_daily_demand"]), 0.5)
        days = 18 + ((i * 7) % 20)
        df.at[i, "current_inventory"] = round(demand * days)
        df.at[i, "forecast_daily_demand"] = demand
        df.at[i, "forecast_7_day_demand"] = demand * 7

    def set_product(i: int, *, days: float | None = None,
                    demand_multiplier: float | None = None,
                    inventory: float | None = None,
                    label: str = "",
                    hint: str = ""):
        if not len(df):
            return
        i %= len(df)
        base = max(float(df.at[i, "average_daily_demand"]), 0.5)
        if demand_multiplier is not None:
            demand = max(base * demand_multiplier, 0.1)
            df.at[i, "average_daily_demand"] = demand
            df.at[i, "forecast_daily_demand"] = demand
            df.at[i, "forecast_7_day_demand"] = demand * 7
        demand = max(float(df.at[i, "forecast_daily_demand"]), 0.1)
        if days is not None:
            df.at[i, "current_inventory"] = round(max(demand * days, 0))
        if inventory is not None:
            df.at[i, "current_inventory"] = round(max(inventory, 0))
        df.at[i, "demo_scenario"] = label
        df.at[i, "demo_action_hint"] = hint

    if scenario == "healthy":
        for i in range(len(df)):
            df.at[i, "demo_scenario"] = "healthy"

    elif scenario == "mixed":
        # 0: stockout — critical
        set_product(0, days=0, demand_multiplier=1.35, label="stockout", hint="REORDER_IMMEDIATELY")
        # 1: critical <1 day — critical
        set_product(1, days=0.7, demand_multiplier=1.20, label="critical_stock", hint="REORDER_IMMEDIATELY")
        # 2: low stock 2 days — warning
        set_product(2, days=2.2, demand_multiplier=1.15, label="low_stock", hint="REORDER")
        # 3: demand spike + limited stock — warning
        set_product(3, days=5, demand_multiplier=2.5, label="demand_spike", hint="PROTECT_STOCK")
        # 4: overstock — discount / bundle
        set_product(4, days=105, demand_multiplier=0.40, label="overstock", hint="CLEARANCE")
        # 5: very slow / clearance — warning
        set_product(5, days=80, demand_multiplier=0.30, label="slow_moving", hint="PROMOTE")
        # 6: best seller — info
        set_product(6, days=24, demand_multiplier=2.0, label="best_seller", hint="KEEP_STOCKED")
        # 7: another best seller — info
        set_product(7, days=28, demand_multiplier=1.8, label="best_seller", hint="KEEP_STOCKED")
        # 8: demand decline — warning
        set_product(8, days=45, demand_multiplier=0.65, label="demand_decline", hint="RECOVER_DEMAND")
        # 9: promotion opportunity — warning
        set_product(9, days=70, demand_multiplier=0.45, label="promotion", hint="PROMOTE")
        # 10: healthy control
        set_product(10, days=30, demand_multiplier=1.0, label="healthy", hint="MONITOR")
        # 11: another high-demand item
        set_product(11, days=16, demand_multiplier=1.6, label="strong_seller", hint="KEEP_STOCKED")
        # 12: clearance
        set_product(12, days=130, demand_multiplier=0.25, label="overstock", hint="CLEARANCE")
        # 13: no-sales proxy — zero demand, stock retained
        set_product(13, inventory=120, demand_multiplier=0.01, label="no_sales", hint="CLEARANCE")

    elif scenario == "critical_stock":
        for i in range(min(8, len(df))):
            set_product(i, days=0.5 + i * 0.15, demand_multiplier=1.25, label="critical_stock", hint="REORDER_IMMEDIATELY")

    elif scenario == "slow_moving":
        for i in range(min(8, len(df))):
            set_product(i, days=60 + i * 6, demand_multiplier=0.30, label="slow_moving", hint="PROMOTE")

    elif scenario == "overstock":
        for i in range(min(10, len(df))):
            set_product(i, days=80 + i * 8, demand_multiplier=0.40, label="overstock", hint="CLEARANCE")

    elif scenario == "best_sellers":
        for i in range(min(8, len(df))):
            set_product(i, days=25 + i, demand_multiplier=2.0 + i * 0.15, label="best_seller", hint="KEEP_STOCKED")

    elif scenario == "demand_spike":
        for i in range(min(8, len(df))):
            set_product(i, days=8 + i, demand_multiplier=2.5 + i * 0.15, label="demand_spike", hint="PROTECT_STOCK")

    elif scenario == "demand_decline":
        for i in range(min(8, len(df))):
            set_product(i, days=40 + i * 4, demand_multiplier=0.45, label="demand_decline", hint="RECOVER_DEMAND")

    elif scenario == "stockout":
        for i in range(min(8, len(df))):
            set_product(i, inventory=0, demand_multiplier=1.3, label="stockout", hint="REORDER_IMMEDIATELY")

    elif scenario == "promotion":
        for i in range(min(10, len(df))):
            set_product(i, days=60 + i * 5, demand_multiplier=0.35, label="promotion", hint="PROMOTE")

    df["days_of_inventory"] = df["current_inventory"] / df["forecast_daily_demand"].replace(0, pd.NA)
    df["days_of_inventory"] = pd.to_numeric(df["days_of_inventory"], errors="coerce").fillna(0.0)

    return df


def scenario_options() -> list[dict]:
    return [{"value": key, "label": label} for key, label in SCENARIOS.items()]
