from __future__ import annotations

import math
import os

import pandas as pd
from fastapi import APIRouter, HTTPException, Query

from app.services.salla_oauth import CURRENT_SALLA_TOKEN
from app.services.salla_token_store import load_token
from app.services.merchant_demo_data import build_merchant_demo_data
from app.services.merchant_features import build_merchant_features
from app.services.action_center import (
    build_action_center,
    build_decision_summary,
)
from app.services.demo_scenarios import (
    apply_demo_scenario,
    scenario_options,
)


router = APIRouter(
    prefix="/api",
    tags=["Dashboard"],
)


# ============================================================
# HELPERS
# ============================================================

def _safe(v, default=0):
    try:
        if v is None or pd.isna(v):
            return default

        value = float(v)

        if not math.isfinite(value):
            return default

        return value

    except Exception:
        return default


def _get_salla_token() -> str | None:
    """
    Get the Salla access token.

    Priority:
    1. Current in-memory OAuth token.
    2. Persisted token from SQLite token store.

    Returns None when no Salla store is connected.
    """

    # First try the current process token.
    if CURRENT_SALLA_TOKEN:
        return CURRENT_SALLA_TOKEN

    # Then try the persisted token.
    try:
        stored_token = load_token()

        if stored_token:
            access_token = stored_token.get("access_token")

            if access_token:
                return access_token

    except Exception as exc:
        print(
            "Failed to load persisted Salla token:",
            repr(exc),
        )

    return None


def _json_records(df: pd.DataFrame) -> list[dict]:
    if df is None or df.empty:
        return []

    x = df.copy()

    for column in x.columns:
        if pd.api.types.is_datetime64_any_dtype(
            x[column]
        ):
            x[column] = x[column].dt.strftime(
                "%Y-%m-%d"
            )

    x = x.replace(
        [float("inf"), float("-inf")],
        0,
    )

    x = x.astype(object).where(
        pd.notna(x),
        None,
    )

    return x.to_dict(
        orient="records"
    )


def _build_demand_from_orders(
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
) -> pd.DataFrame:

    columns = [
        "product_id",
        "date",
        "quantity",
    ]

    if (
        orders is None
        or orders.empty
        or order_items is None
        or order_items.empty
    ):
        return pd.DataFrame(
            columns=columns
        )

    orders_df = orders.copy()
    items_df = order_items.copy()

    orders_df["order_id"] = (
        orders_df["order_id"]
        .astype(str)
    )

    items_df["order_id"] = (
        items_df["order_id"]
        .astype(str)
    )

    orders_df["order_date"] = pd.to_datetime(
        orders_df["order_date"],
        errors="coerce",
    )

    items_df["product_id"] = pd.to_numeric(
        items_df["product_id"],
        errors="coerce",
    )

    items_df["quantity"] = pd.to_numeric(
        items_df["quantity"],
        errors="coerce",
    ).fillna(0)

    demand = items_df.merge(
        orders_df[
            [
                "order_id",
                "order_date",
            ]
        ],
        on="order_id",
        how="inner",
    )

    demand = demand[
        demand["product_id"].notna()
        & demand["order_date"].notna()
        & (demand["quantity"] > 0)
    ].copy()

    if demand.empty:
        return pd.DataFrame(
            columns=columns
        )

    demand["product_id"] = (
        demand["product_id"]
        .astype(int)
    )

    demand["date"] = (
        demand["order_date"]
        .dt.normalize()
    )

    return (
        demand
        .groupby(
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


def _add_demand_change(
    features: pd.DataFrame,
    demand: pd.DataFrame,
) -> pd.DataFrame:

    if demand is None or demand.empty:

        features[
            "last_7_day_demand"
        ] = 0.0

        features[
            "last_30_day_demand"
        ] = 0.0

        features[
            "previous_30_day_demand"
        ] = 0.0

        features[
            "demand_change_pct"
        ] = 0.0

        return features

    demand_df = demand.copy()

    demand_df["date"] = pd.to_datetime(
        demand_df["date"],
        errors="coerce",
    )

    latest = demand_df["date"].max()

    rows = []

    for product_id, group in demand_df.groupby(
        "product_id"
    ):

        last_7 = float(
            group.loc[
                group["date"]
                >= latest
                - pd.Timedelta(days=6),
                "quantity",
            ].sum()
        )

        last_30 = float(
            group.loc[
                group["date"]
                >= latest
                - pd.Timedelta(days=29),
                "quantity",
            ].sum()
        )

        previous_30 = float(
            group.loc[
                (
                    group["date"]
                    >= latest
                    - pd.Timedelta(days=59)
                )
                & (
                    group["date"]
                    <= latest
                    - pd.Timedelta(days=30)
                ),
                "quantity",
            ].sum()
        )

        if previous_30 > 0:

            change = (
                (last_30 - previous_30)
                / previous_30
                * 100
            )

        else:

            change = (
                100.0
                if last_30 > 0
                else 0.0
            )

        rows.append(
            {
                "product_id": int(
                    product_id
                ),
                "last_7_day_demand": last_7,
                "last_30_day_demand": last_30,
                "previous_30_day_demand": previous_30,
                "demand_change_pct": change,
            }
        )

    return features.merge(
        pd.DataFrame(rows),
        on="product_id",
        how="left",
    )


# ============================================================
# DASHBOARD
# ============================================================

@router.get("/dashboard")
def get_dashboard(
    scenario: str = Query(
        default=None
    )
):

    # --------------------------------------------------------
    # Determine data mode
    # --------------------------------------------------------

    access_token = _get_salla_token()

    # If no Salla connection exists, automatically use
    # demo data instead of returning HTTP 401.
    demo_mode = not bool(access_token)

    # --------------------------------------------------------
    # Scenario
    # --------------------------------------------------------

    scenario = (
        scenario
        or os.getenv(
            "DEMO_SCENARIO",
            "mixed",
        )
    ).strip().lower()

    # --------------------------------------------------------
    # Load merchant data
    # --------------------------------------------------------

    try:

        data = build_merchant_demo_data(
            access_token=access_token,
            synthetic_days=180,
        )

    except Exception as exc:

        print(
            "Dashboard data loading failed:",
            repr(exc),
        )

        # If a connected Salla store fails, return
        # a meaningful API error instead of silently
        # hiding a real integration problem.
        if not demo_mode:
            raise HTTPException(
                status_code=502,
                detail=(
                    "Unable to load merchant "
                    "data from Salla."
                ),
            )

        # Demo mode should also fail loudly if the
        # demo dataset itself cannot be generated.
        raise HTTPException(
            status_code=500,
            detail=(
                "Unable to load demo merchant data."
            ),
        )

    # --------------------------------------------------------
    # Prepare data
    # --------------------------------------------------------

    products = data["products"].copy()
    orders = data["orders"].copy()
    order_items = data["order_items"].copy()
    inventory = data["inventory"].copy()

    demand = _build_demand_from_orders(
        orders,
        order_items,
    )

    features = build_merchant_features(
        products,
        demand,
        inventory,
    )

    features = _add_demand_change(
        features,
        demand,
    )

    features = apply_demo_scenario(
        features,
        scenario,
    )

    # --------------------------------------------------------
    # Normalize feature columns
    # --------------------------------------------------------

    if "demo_scenario" in features.columns:

        features["scenario"] = (
            features["demo_scenario"]
            .fillna("healthy")
            .replace(
                "",
                "healthy",
            )
        )

    else:

        features["scenario"] = "healthy"

    features[
        "average_daily_demand"
    ] = pd.to_numeric(
        features[
            "average_daily_demand"
        ],
        errors="coerce",
    ).fillna(0.0)

    features[
        "current_inventory"
    ] = pd.to_numeric(
        features[
            "current_inventory"
        ],
        errors="coerce",
    ).fillna(0.0)

    features[
        "days_of_inventory"
    ] = pd.to_numeric(
        features[
            "days_of_inventory"
        ],
        errors="coerce",
    ).fillna(0.0)

    features[
        "forecast_daily_demand"
    ] = features[
        "average_daily_demand"
    ]

    features[
        "forecast_7_day_demand"
    ] = (
        features[
            "average_daily_demand"
        ]
        * 7
    )

    # --------------------------------------------------------
    # Action center
    # --------------------------------------------------------

    actions = build_action_center(
        features,
        max_actions=12,
    )

    decision = build_decision_summary(
        actions
    )

    # --------------------------------------------------------
    # Inventory groups
    # --------------------------------------------------------

    days = features[
        "days_of_inventory"
    ]

    critical_stock = features[
        days < 1
    ]

    watch_stock = features[
        (days >= 1)
        & (days < 7)
    ]

    overstock = features[
        days >= 60
    ]

    slow = features[
        features[
            "average_daily_demand"
        ]
        <= 2
    ]

    strong = features[
        features[
            "average_daily_demand"
        ]
        >= 8
    ]

    # --------------------------------------------------------
    # Demand metrics
    # --------------------------------------------------------

    total_demand = float(
        features[
            "average_daily_demand"
        ].sum()
    )

    top_products = (
        features
        .sort_values(
            "average_daily_demand",
            ascending=False,
        )
        .head(6)
        .copy()
    )

    top_5_demand = float(
        top_products
        .head(5)[
            "average_daily_demand"
        ]
        .sum()
    )

    top_5_share = (
        top_5_demand
        / total_demand
        * 100
        if total_demand
        else 0
    )

    # --------------------------------------------------------
    # Reorder requirement
    # --------------------------------------------------------

    reorder_need = int(
        sum(
            max(
                float(
                    action.get(
                        "daily_demand",
                        0,
                    )
                )
                * 7
                -
                float(
                    action.get(
                        "current_inventory",
                        0,
                    )
                ),
                0,
            )
            for action in actions
            if action.get("type")
            in {
                "stockout",
                "critical_stock",
                "low_stock",
            }
        )
    )

    # --------------------------------------------------------
    # Recent orders
    # --------------------------------------------------------

    if not orders.empty:

        recent_orders = (
            orders
            .sort_values(
                "order_date",
                ascending=False,
            )
            .head(10)
        )

    else:

        recent_orders = orders

    # --------------------------------------------------------
    # Top product
    # --------------------------------------------------------

    top = (
        top_products.iloc[0]
        if not top_products.empty
        else None
    )

    # --------------------------------------------------------
    # Today's recommendation
    # --------------------------------------------------------

    if decision["critical"]:

        today_title = (
            "Resolve critical stock risk first"
        )

        today_priority = "critical"

    elif actions:

        today_title = (
            "Review today's merchant actions"
        )

        today_priority = "warning"

    else:

        today_title = (
            "Maintain current momentum"
        )

        today_priority = "info"

    if actions:

        today_message = (
            f"There are "
            f"{decision['critical']} critical "
            f"and "
            f"{decision['warning']} warning "
            f"signals. Start with the "
            f"highest-priority action below."
        )

    else:

        today_message = (
            "No urgent merchant actions "
            "were detected today. Continue "
            "monitoring demand, stock and "
            "product performance."
        )

    today = {
        "title": today_title,
        "message": today_message,
        "action_type": (
            actions[0]["type"]
            if actions
            else "monitor"
        ),
        "priority": today_priority,
    }

    # --------------------------------------------------------
    # Store status
    # --------------------------------------------------------

    if len(critical_stock):

        store_status = (
            "Immediate stock attention required"
        )

    elif len(watch_stock):

        store_status = (
            "Some products need "
            "replenishment planning"
        )

    elif len(overstock):

        store_status = (
            "Inventory is healthy, but "
            "excess stock needs sales acceleration"
        )

    elif len(slow):

        store_status = (
            "Some products need "
            "sales acceleration"
        )

    elif len(strong):

        store_status = (
            "Strong products are "
            "driving the store"
        )

    else:

        store_status = (
            "Inventory and demand "
            "are currently healthy"
        )

    # ========================================================
    # RESPONSE
    # ========================================================

    return {

        "success": True,

        # Explicitly tell the frontend/recruiter
        # whether this is real Salla data or demo data.
        "connection": {
            "connected": not demo_mode,
            "mode": (
                "demo"
                if demo_mode
                else "salla"
            ),
            "message": (
                "Demo environment using "
                "sample merchant data."
                if demo_mode
                else
                "Connected to Salla merchant store."
            ),
        },

        "summary": {

            "total_products": int(
                len(products)
            ),

            "total_orders": int(
                len(orders)
            ),

            "total_revenue": (
                round(
                    _safe(
                        orders.get(
                            "total_amount",
                            pd.Series(
                                dtype=float
                            ),
                        ).sum()
                    ),
                    2,
                )
                if not orders.empty
                else 0
            ),

            "daily_demand": round(
                total_demand,
                2,
            ),

            "low_stock_products": int(
                len(watch_stock)
            ),

            "critical_stock_products": int(
                len(critical_stock)
            ),

            "overstock_products": int(
                len(overstock)
            ),

            "slow_selling_products": int(
                len(slow)
            ),

            "strong_selling_products": int(
                len(strong)
            ),

            "action_count": len(actions),

            "critical_actions": decision[
                "critical"
            ],

            "warning_actions": decision[
                "warning"
            ],

            "info_actions": decision[
                "info"
            ],

            "reorder_need_7_days": (
                reorder_need
            ),

            "demand_concentration_top5": round(
                top_5_share,
                1,
            ),

            "store_status": store_status,

            "demo_scenario": scenario,
        },

        "today": today,

        "actions": actions,

        "top_products": _json_records(
            top_products
        ),

        "top_product": (
            {
                "product_id": int(
                    top.product_id
                ),
                "name": str(
                    top.name
                ),
                "daily_demand": round(
                    float(
                        top.average_daily_demand
                    ),
                    2,
                ),
            }
            if top is not None
            else None
        ),

        "products": _json_records(
            features
        ),

        "recent_orders": _json_records(
            recent_orders
        ),

        "scenarios": {

            "active": scenario,

            "available": (
                scenario_options()
            ),

            "critical_stock": int(
                len(critical_stock)
            ),

            "low_stock": int(
                len(watch_stock)
            ),

            "overstock": int(
                len(overstock)
            ),

            "slow_sellers": int(
                len(slow)
            ),

            "strong_sellers": int(
                len(strong)
            ),

            "healthy": int(
                len(
                    features[
                        (days >= 7)
                        & (days < 60)
                    ]
                )
            ),
        },

        "data_sources": {

            "products": (
                "demo"
                if demo_mode
                else "salla"
            ),

            "real_orders": int(
                len(
                    data["real_orders"]
                )
            ),

            "synthetic_orders": int(
                len(
                    data["synthetic_orders"]
                )
            ),

            "total_orders": int(
                len(orders)
            ),

            "history_days": 180,

            "mode": (
                "demo"
                if demo_mode
                else "salla"
            ),
        },
    }


# ============================================================
# SCENARIOS
# ============================================================

@router.get(
    "/dashboard/scenarios"
)
def get_scenarios():

    return {
        "success": True,
        "scenarios": scenario_options(),
    }