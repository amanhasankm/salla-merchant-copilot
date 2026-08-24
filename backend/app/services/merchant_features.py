from __future__ import annotations

import pandas as pd


def build_merchant_features(products: pd.DataFrame, demand: pd.DataFrame, inventory: pd.DataFrame) -> pd.DataFrame:
    if products is None or products.empty:
        return pd.DataFrame()

    df = products.copy()
    df["product_id"] = pd.to_numeric(df["product_id"], errors="coerce")
    df = df[df["product_id"].notna()].copy()
    df["product_id"] = df["product_id"].astype(int)

    for col, default in [("name", "Product"), ("sku", ""), ("category", ""), ("price", 0.0)]:
        if col not in df.columns:
            df[col] = default
    df["price"] = pd.to_numeric(df["price"], errors="coerce").fillna(0.0)

    # ---------------- Demand ----------------
    if demand is not None and not demand.empty:
        d = demand.copy()
        d["product_id"] = pd.to_numeric(d["product_id"], errors="coerce")
        d["quantity"] = pd.to_numeric(d["quantity"], errors="coerce").fillna(0.0)
        if "date" in d.columns:
            d["date"] = pd.to_datetime(d["date"], errors="coerce")
        else:
            d["date"] = pd.NaT
        d = d[d["product_id"].notna()].copy()
        d["product_id"] = d["product_id"].astype(int)

        if d["date"].notna().any():
            daily = d.dropna(subset=["date"]).groupby(["product_id", "date"], as_index=False)["quantity"].sum()
            summary = daily.groupby("product_id").agg(
                average_daily_demand=("quantity", "mean"),
                demand_std=("quantity", "std"),
                active_sales_days=("quantity", lambda x: int((x > 0).sum())),
                total_units_sold=("quantity", "sum"),
            ).reset_index()
        else:
            summary = d.groupby("product_id").agg(
                average_daily_demand=("quantity", "mean"),
                demand_std=("quantity", "std"),
                active_sales_days=("quantity", lambda x: int((x > 0).sum())),
                total_units_sold=("quantity", "sum"),
            ).reset_index()
        df = df.merge(summary, on="product_id", how="left")
    else:
        df["average_daily_demand"] = 0.0
        df["demand_std"] = 0.0
        df["active_sales_days"] = 0
        df["total_units_sold"] = 0.0

    # ---------------- Inventory ----------------
    if inventory is not None and not inventory.empty:
        inv = inventory.copy()
        inv["product_id"] = pd.to_numeric(inv["product_id"], errors="coerce")
        inv["quantity"] = pd.to_numeric(inv["quantity"], errors="coerce").fillna(0.0)
        inv = inv[inv["product_id"].notna()].copy()
        inv["product_id"] = inv["product_id"].astype(int)
        if "date" in inv.columns:
            inv["date"] = pd.to_datetime(inv["date"], errors="coerce")
            latest = inv.sort_values("date").groupby("product_id").tail(1)
        else:
            latest = inv.groupby("product_id").tail(1)
        latest = latest[["product_id", "quantity"]].rename(columns={"quantity": "current_inventory"})
        df = df.merge(latest, on="product_id", how="left")
    else:
        df["current_inventory"] = 0.0

    numeric = ["average_daily_demand", "demand_std", "active_sales_days", "total_units_sold", "current_inventory"]
    for col in numeric:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

    df["forecast_daily_demand"] = df["average_daily_demand"].clip(lower=0.0)
    df["forecast_7_day_demand"] = df["forecast_daily_demand"] * 7.0
    df["days_of_inventory"] = df["current_inventory"] / df["forecast_daily_demand"].replace(0, pd.NA)
    df["days_of_inventory"] = pd.to_numeric(df["days_of_inventory"], errors="coerce").fillna(0.0)

    # Useful baseline labels; demo scenario may override these later.
    df["inventory_status"] = df["days_of_inventory"].map(
        lambda x: "Stockout" if x <= 0 else "Critical" if x < 1 else "Watch" if x < 7 else "Overstock" if x >= 60 else "Healthy"
    )
    df["demand_status"] = df["average_daily_demand"].map(
        lambda x: "No Sales" if x <= 0.05 else "Slow Moving" if x <= 2 else "Strong Seller" if x >= 8 else "Normal Demand"
    )
    df["scenario"] = df["inventory_status"]
    df["action_type"] = "MONITOR"
    df["recommended_discount"] = 0
    df["recommended_quantity"] = 0
    df["demand_rank"] = df["average_daily_demand"].rank(method="first", ascending=False).astype(int)
    total_demand = float(df["average_daily_demand"].sum())
    df["demand_share"] = df["average_daily_demand"] / total_demand if total_demand > 0 else 0.0
    return df.reset_index(drop=True)
