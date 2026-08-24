from __future__ import annotations

import math
import os
import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from app.services.salla_oauth import CURRENT_SALLA_TOKEN
from app.services.merchant_demo_data import build_merchant_demo_data
from app.services.merchant_features import build_merchant_features
from app.services.action_center import build_action_center, build_decision_summary
from app.services.demo_scenarios import apply_demo_scenario, scenario_options

router = APIRouter(prefix="/api", tags=["Dashboard"])


def _safe(v, default=0):
    try:
        if v is None or pd.isna(v) or not math.isfinite(float(v)):
            return default
        return float(v)
    except Exception:
        return default


def _json_records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []
    x = df.copy()
    for c in x.columns:
        if pd.api.types.is_datetime64_any_dtype(x[c]):
            x[c] = x[c].dt.strftime("%Y-%m-%d")
    x = x.replace([float("inf"), float("-inf")], 0)
    x = x.astype(object).where(pd.notna(x), None)
    return x.to_dict(orient="records")


def _build_demand_from_orders(orders: pd.DataFrame, order_items: pd.DataFrame) -> pd.DataFrame:
    cols = ["product_id", "date", "quantity"]
    if orders is None or orders.empty or order_items is None or order_items.empty:
        return pd.DataFrame(columns=cols)
    o = orders.copy(); i = order_items.copy()
    o["order_id"] = o["order_id"].astype(str)
    i["order_id"] = i["order_id"].astype(str)
    o["order_date"] = pd.to_datetime(o["order_date"], errors="coerce")
    i["product_id"] = pd.to_numeric(i["product_id"], errors="coerce")
    i["quantity"] = pd.to_numeric(i["quantity"], errors="coerce").fillna(0)
    d = i.merge(o[["order_id", "order_date"]], on="order_id", how="inner")
    d = d[d["product_id"].notna() & d["order_date"].notna() & (d["quantity"] > 0)].copy()
    if d.empty:
        return pd.DataFrame(columns=cols)
    d["product_id"] = d["product_id"].astype(int)
    d["date"] = d["order_date"].dt.normalize()
    return d.groupby(["product_id", "date"], as_index=False)["quantity"].sum().sort_values(["product_id", "date"])


def _add_demand_change(features: pd.DataFrame, demand: pd.DataFrame) -> pd.DataFrame:
    if demand is None or demand.empty:
        features["last_7_day_demand"] = 0.0
        features["last_30_day_demand"] = 0.0
        features["previous_30_day_demand"] = 0.0
        features["demand_change_pct"] = 0.0
        return features
    d = demand.copy(); d["date"] = pd.to_datetime(d["date"], errors="coerce")
    latest = d["date"].max()
    rows = []
    for pid, g in d.groupby("product_id"):
        last7 = float(g.loc[g.date >= latest - pd.Timedelta(days=6), "quantity"].sum())
        last30 = float(g.loc[g.date >= latest - pd.Timedelta(days=29), "quantity"].sum())
        prev30 = float(g.loc[(g.date >= latest - pd.Timedelta(days=59)) & (g.date <= latest - pd.Timedelta(days=30)), "quantity"].sum())
        change = ((last30 - prev30) / prev30 * 100) if prev30 > 0 else (100.0 if last30 > 0 else 0.0)
        rows.append({"product_id": int(pid), "last_7_day_demand": last7, "last_30_day_demand": last30, "previous_30_day_demand": prev30, "demand_change_pct": change})
    return features.merge(pd.DataFrame(rows), on="product_id", how="left")


@router.get("/dashboard")
def get_dashboard(scenario: str = Query(default=None)):
    if not CURRENT_SALLA_TOKEN:
        raise HTTPException(status_code=401, detail="Salla store is not connected.")

    scenario = (scenario or os.getenv("DEMO_SCENARIO", "mixed")).strip().lower()
    try:
        data = build_merchant_demo_data(access_token=CURRENT_SALLA_TOKEN, synthetic_days=180)
    except Exception as exc:
        print("Dashboard data loading failed:", repr(exc))
        raise HTTPException(status_code=502, detail="Unable to load merchant data from Salla.")

    products = data["products"].copy(); orders = data["orders"].copy()
    order_items = data["order_items"].copy(); inventory = data["inventory"].copy()
    demand = _build_demand_from_orders(orders, order_items)
    features = build_merchant_features(products, demand, inventory)
    features = _add_demand_change(features, demand)
    features = apply_demo_scenario(features, scenario)

    # Demo scenario labels become the authoritative decision signal.
    features["scenario"] = features.get("demo_scenario", "healthy").replace("", "healthy")
    features["average_daily_demand"] = pd.to_numeric(features["average_daily_demand"], errors="coerce").fillna(0.0)
    features["current_inventory"] = pd.to_numeric(features["current_inventory"], errors="coerce").fillna(0.0)
    features["days_of_inventory"] = pd.to_numeric(features["days_of_inventory"], errors="coerce").fillna(0.0)
    features["forecast_daily_demand"] = features["average_daily_demand"]
    features["forecast_7_day_demand"] = features["average_daily_demand"] * 7

    actions = build_action_center(features, max_actions=12)
    decision = build_decision_summary(actions)
    days = features["days_of_inventory"]
    critical_stock = features[days < 1]
    watch_stock = features[(days >= 1) & (days < 7)]
    overstock = features[days >= 60]
    slow = features[features["average_daily_demand"] <= 2]
    strong = features[features["average_daily_demand"] >= 8]

    total_demand = float(features["average_daily_demand"].sum())
    top_products = features.sort_values("average_daily_demand", ascending=False).head(6).copy()
    top5_share = (float(top_products.head(5)["average_daily_demand"].sum()) / total_demand * 100) if total_demand else 0
    reorder_need = int(sum(max(float(r.get("daily_demand", 0)) * 7 - float(r.get("current_inventory", 0)), 0) for r in actions if r.get("type") in {"stockout", "critical_stock", "low_stock"}))

    recent_orders = orders.sort_values("order_date", ascending=False).head(10) if not orders.empty else orders
    top = top_products.iloc[0] if not top_products.empty else None

    today = {
        "title": "Resolve critical stock risk first" if decision["critical"] else "Review today's merchant actions" if actions else "Maintain current momentum",
        "message": (f"There are {decision['critical']} critical and {decision['warning']} warning signals. Start with the highest-priority action below." if actions else "No urgent merchant actions were detected today. Continue monitoring demand, stock and product performance."),
        "action_type": actions[0]["type"] if actions else "monitor",
        "priority": "critical" if decision["critical"] else "warning" if decision["warning"] else "info",
    }

    store_status = (
        "Immediate stock attention required" if len(critical_stock) else
        "Some products need replenishment planning" if len(watch_stock) else
        "Inventory is healthy, but excess stock needs sales acceleration" if len(overstock) else
        "Some products need sales acceleration" if len(slow) else
        "Strong products are driving the store" if len(strong) else
        "Inventory and demand are currently healthy"
    )

    return {
        "success": True,
        "summary": {
            "total_products": int(len(products)),
            "total_orders": int(len(orders)),
            "total_revenue": round(_safe(orders.get("total_amount", pd.Series(dtype=float)).sum()), 2) if not orders.empty else 0,
            "daily_demand": round(total_demand, 2),
            "low_stock_products": int(len(watch_stock)),
            "critical_stock_products": int(len(critical_stock)),
            "overstock_products": int(len(overstock)),
            "slow_selling_products": int(len(slow)),
            "strong_selling_products": int(len(strong)),
            "action_count": len(actions),
            "critical_actions": decision["critical"],
            "warning_actions": decision["warning"],
            "info_actions": decision["info"],
            "reorder_need_7_days": reorder_need,
            "demand_concentration_top5": round(top5_share, 1),
            "store_status": store_status,
            "demo_scenario": scenario,
        },
        "today": today,
        "actions": actions,
        "top_products": _json_records(top_products),
        "top_product": ({"product_id": int(top.product_id), "name": str(top.name), "daily_demand": round(float(top.average_daily_demand), 2)} if top is not None else None),
        "products": _json_records(features),
        "recent_orders": _json_records(recent_orders),
        "scenarios": {
            "active": scenario,
            "available": scenario_options(),
            "critical_stock": int(len(critical_stock)),
            "low_stock": int(len(watch_stock)),
            "overstock": int(len(overstock)),
            "slow_sellers": int(len(slow)),
            "strong_sellers": int(len(strong)),
            "healthy": int(len(features[(days >= 7) & (days < 60)])),
        },
        "data_sources": {
            "products": "salla",
            "real_orders": int(len(data["real_orders"])),
            "synthetic_orders": int(len(data["synthetic_orders"])),
            "total_orders": int(len(orders)),
            "history_days": 180,
            "mode": "demo",
        },
    }


@router.get("/dashboard/scenarios")
def get_scenarios():
    return {"success": True, "scenarios": scenario_options()}
