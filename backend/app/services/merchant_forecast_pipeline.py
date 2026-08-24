import pandas as pd

from app.services.demand_forecaster import (
    prepare_daily_demand,
)

from app.services.model_selector import (
    select_best_forecast_model,
)

from app.services.stockout_forecaster import (
    build_stockout_forecast,
)

from app.services.stockout_pipeline import (
    build_stockout_risk_report,
)


def build_merchant_forecast_report(
    products: pd.DataFrame,
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    inventory: pd.DataFrame,
    forecast_days: int = 7,
    min_history_days: int = 60,
    step_days: int = 7,
    alpha: float = 0.3,
) -> pd.DataFrame:
    """
    Build a forecasting and stockout report
    for every product.

    Combines:

    - Existing stockout risk engine
    - Demand forecasting
    - Model selection
    - Stockout prediction
    """

    products = products.copy()
    orders = orders.copy()
    order_items = order_items.copy()
    inventory = inventory.copy()

    # =====================================================
    # EXISTING RISK REPORT
    # =====================================================

    risk_report = build_stockout_risk_report(
        products=products,
        orders=orders,
        order_items=order_items,
        inventory=inventory,
    )

    if risk_report.empty:
        return pd.DataFrame()

    results = []

    # =====================================================
    # PROCESS EVERY PRODUCT
    # =====================================================

    for _, product in products.iterrows():

        product_id = int(
            product["product_id"]
        )

        # -------------------------------------------------
        # Prepare demand history
        # -------------------------------------------------

        daily_demand = prepare_daily_demand(
            orders=orders,
            order_items=order_items,
            product_id=product_id,
        )

        if daily_demand.empty:
            continue

        # -------------------------------------------------
        # Model selection
        # -------------------------------------------------

        model_result = (
            select_best_forecast_model(
                daily_demand=daily_demand,
                forecast_days=forecast_days,
                min_history_days=min_history_days,
                step_days=step_days,
                alpha=alpha,
            )
        )

        best_model = model_result[
            "best_model"
        ]

        if best_model is None:
            continue

        # -------------------------------------------------
        # Current inventory
        # -------------------------------------------------

        product_inventory = inventory[
            inventory["product_id"]
            == product_id
        ].copy()

        if product_inventory.empty:
            continue

        product_inventory["date"] = (
            pd.to_datetime(
                product_inventory["date"]
            )
        )

        product_inventory = (
            product_inventory
            .sort_values("date")
        )

        current_inventory = float(
            product_inventory.iloc[-1][
                "quantity"
            ]
        )

        # -------------------------------------------------
        # Stockout forecast
        # -------------------------------------------------

        forecast_result = (
            build_stockout_forecast(
                daily_demand=daily_demand,
                current_inventory=current_inventory,
                selected_model=best_model,
                alpha=alpha,
            )
        )

        # -------------------------------------------------
        # Existing risk information
        # -------------------------------------------------

        risk_rows = risk_report[
            risk_report["product_id"]
            == product_id
        ]

        if risk_rows.empty:
            continue

        risk_row = risk_rows.iloc[0]

        # -------------------------------------------------
        # Combine everything
        # -------------------------------------------------

        results.append(
            {
                "product_id": product_id,

                "product_name": product[
                    "name"
                ],

                "category": product[
                    "category"
                ],

                "unit_price": float(
                    product["price"]
                ),

                "current_inventory": (
                    current_inventory
                ),

                # -----------------------------
                # Risk engine
                # -----------------------------

                "risk": risk_row[
                    "risk"
                ],

                "days_remaining": (
                    risk_row[
                        "days_remaining"
                    ]
                ),

                "demand_acceleration": (
                    risk_row[
                        "demand_acceleration"
                    ]
                ),

                "inventory_value": (
                    risk_row[
                        "inventory_value"
                    ]
                ),

                "urgency_score": (
                    risk_row[
                        "urgency_score"
                    ]
                ),

                "priority_score": (
                    risk_row[
                        "priority_score"
                    ]
                ),

                # -----------------------------
                # Forecasting
                # -----------------------------

                "best_model": best_model,

                "baseline_mae": (
                    model_result[
                        "baseline_mae"
                    ]
                ),

                "ewma_mae": (
                    model_result[
                        "ewma_mae"
                    ]
                ),

                "baseline_rmse": (
                    model_result[
                        "baseline_rmse"
                    ]
                ),

                "ewma_rmse": (
                    model_result[
                        "ewma_rmse"
                    ]
                ),

                "forecast_daily_demand": (
                    forecast_result[
                        "forecast_daily_demand"
                    ]
                ),

                "forecast_7d_demand": (
                    forecast_result[
                        "forecast_7d_demand"
                    ]
                ),

                # -----------------------------
                # Stockout prediction
                # -----------------------------

                "predicted_days_remaining": (
                    forecast_result[
                        "predicted_days_remaining"
                    ]
                ),

                "predicted_stockout_date": (
                    forecast_result[
                        "predicted_stockout_date"
                    ]
                ),

                "will_stockout": (
                    forecast_result[
                        "will_stockout"
                    ]
                ),
            }
        )

    # =====================================================
    # CREATE FINAL DATAFRAME
    # =====================================================

    report = pd.DataFrame(
        results
    )

    if report.empty:
        return report

    # =====================================================
    # SORT BY RISK AND FORECAST URGENCY
    # =====================================================

    risk_priority = {
        "CRITICAL": 0,
        "HIGH": 1,
        "MEDIUM": 2,
        "LOW": 3,
    }

    report["risk_priority"] = (
        report["risk"]
        .map(risk_priority)
        .fillna(99)
    )

    report = (
        report
        .sort_values(
            by=[
                "risk_priority",
                "predicted_days_remaining",
                "priority_score",
            ],
            ascending=[
                True,
                True,
                False,
            ],
        )
        .drop(
            columns=[
                "risk_priority"
            ]
        )
        .reset_index(
            drop=True
        )
    )

    return report