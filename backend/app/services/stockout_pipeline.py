import pandas as pd

from app.services.stockout_engine import (
    calculate_stockout_risk,
)


def build_stockout_risk_report(
    products: pd.DataFrame,
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    inventory: pd.DataFrame,
) -> pd.DataFrame:

    # =====================================================
    # 1. COPY INPUT DATA
    # =====================================================

    products = products.copy()
    orders = orders.copy()
    order_items = order_items.copy()
    inventory = inventory.copy()


    # =====================================================
    # 2. PREPARE ORDERS
    # =====================================================

    orders["order_date"] = pd.to_datetime(
        orders["order_date"]
    )

    completed_orders = orders[
        orders["status"] == "completed"
    ].copy()


    # =====================================================
    # 3. BUILD DAILY PRODUCT SALES
    # =====================================================

    sales = completed_orders.merge(
        order_items,
        on="order_id",
        how="inner",
    )

    sales["date"] = (
        sales["order_date"]
        .dt.normalize()
    )

    daily_sales = (
        sales
        .groupby(
            [
                "date",
                "product_id",
            ],
            as_index=False,
        )["quantity"]
        .sum()
    )


    # =====================================================
    # 4. DETERMINE LATEST SALES DATE
    # =====================================================

    if daily_sales.empty:
        return pd.DataFrame()

    last_date = daily_sales["date"].max()


    # =====================================================
    # 5. CALCULATE RISK FOR EVERY PRODUCT
    # =====================================================

    results = []


    for _, product in products.iterrows():

        product_id = int(
            product["product_id"]
        )


        # -------------------------------------------------
        # Product sales
        # -------------------------------------------------

        product_sales = daily_sales[
            daily_sales["product_id"]
            == product_id
        ].copy()


        # -------------------------------------------------
        # Skip products with no sales
        # -------------------------------------------------

        if product_sales.empty:
            continue


        # -------------------------------------------------
        # Last 7 days
        # -------------------------------------------------

        last_7_days = product_sales[
            product_sales["date"]
            >= (
                last_date
                - pd.Timedelta(days=6)
            )
        ]


        # -------------------------------------------------
        # Last 30 days
        # -------------------------------------------------

        last_30_days = product_sales[
            product_sales["date"]
            >= (
                last_date
                - pd.Timedelta(days=29)
            )
        ]


        # -------------------------------------------------
        # Average daily demand
        # -------------------------------------------------

        avg_7d = (
            last_7_days["quantity"].sum()
            / 7
        )

        avg_30d = (
            last_30_days["quantity"].sum()
            / 30
        )


        # -------------------------------------------------
        # Current inventory
        # -------------------------------------------------

        product_inventory = inventory[
            inventory["product_id"]
            == product_id
        ].copy()


        if product_inventory.empty:
            continue


        # Sort inventory chronologically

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
            product_inventory
            .iloc[-1]["quantity"]
        )


        # -------------------------------------------------
        # Product price
        # -------------------------------------------------

        unit_price = float(
            product["price"]
        )


        # -------------------------------------------------
        # Run V2 stockout engine
        # -------------------------------------------------

        risk_result = calculate_stockout_risk(
            current_inventory=current_inventory,
            avg_7d_demand=avg_7d,
            avg_30d_demand=avg_30d,
            unit_price=unit_price,
        )


        # -------------------------------------------------
        # Store ALL V2 results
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

                "unit_price": (
                    unit_price
                ),

                "current_inventory": (
                    risk_result[
                        "current_inventory"
                    ]
                ),

                "avg_7d_demand": (
                    risk_result[
                        "avg_7d_demand"
                    ]
                ),

                "avg_30d_demand": (
                    risk_result[
                        "avg_30d_demand"
                    ]
                ),

                "days_remaining": (
                    risk_result[
                        "estimated_days_remaining"
                    ]
                ),

                "estimated_days_7d": (
                    risk_result[
                        "estimated_days_7d"
                    ]
                ),

                "estimated_days_30d": (
                    risk_result[
                        "estimated_days_30d"
                    ]
                ),

                "demand_acceleration": (
                    risk_result[
                        "demand_acceleration"
                    ]
                ),

                "inventory_value": (
                    risk_result[
                        "inventory_value"
                    ]
                ),

                "urgency_score": (
                    risk_result[
                        "urgency_score"
                    ]
                ),

                "acceleration_score": (
                    risk_result[
                        "acceleration_score"
                    ]
                ),

                "priority_score": (
                    risk_result[
                        "priority_score"
                    ]
                ),

                "risk": (
                    risk_result[
                        "risk"
                    ]
                ),
            }
        )


    # =====================================================
    # 6. CREATE DATAFRAME
    # =====================================================

    report = pd.DataFrame(
        results
    )


    # =====================================================
    # 7. EMPTY REPORT CHECK
    # =====================================================

    if report.empty:
        return report


    # =====================================================
    # 8. RISK PRIORITY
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


    # =====================================================
    # 9. SORT REPORT
    #
    # First:
    #     CRITICAL
    #     HIGH
    #     MEDIUM
    #     LOW
    #
    # Then:
    #     Higher priority score first
    #
    # Then:
    #     Fewer days remaining first
    # =====================================================

    report = (
        report
        .sort_values(
            by=[
                "risk_priority",
                "priority_score",
                "days_remaining",
            ],
            ascending=[
                True,
                False,
                True,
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


    # =====================================================
    # 10. RETURN
    # =====================================================

    return report