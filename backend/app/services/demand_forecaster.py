import pandas as pd


def prepare_daily_demand(
    orders: pd.DataFrame,
    order_items: pd.DataFrame,
    product_id: int,
) -> pd.DataFrame:
    """
    Build a complete daily demand series for one product.

    Missing sales days are filled with zero.
    """

    orders = orders.copy()
    order_items = order_items.copy()

    orders["order_date"] = pd.to_datetime(
        orders["order_date"]
    )

    completed_orders = orders[
        orders["status"] == "completed"
    ].copy()

    sales = completed_orders.merge(
        order_items,
        on="order_id",
        how="inner",
    )

    sales["date"] = (
        sales["order_date"]
        .dt.normalize()
    )

    product_sales = sales[
        sales["product_id"] == product_id
    ].copy()

    if product_sales.empty:
        return pd.DataFrame(
            columns=[
                "date",
                "quantity",
            ]
        )

    daily_demand = (
        product_sales
        .groupby("date")["quantity"]
        .sum()
        .reset_index()
    )

    # -----------------------------------------------------
    # Fill missing dates with zero demand
    # -----------------------------------------------------

    full_dates = pd.date_range(
        start=daily_demand["date"].min(),
        end=daily_demand["date"].max(),
        freq="D",
    )

    daily_demand = (
        daily_demand
        .set_index("date")
        .reindex(
            full_dates,
            fill_value=0,
        )
        .rename_axis("date")
        .reset_index()
    )

    return daily_demand


def seven_day_average_forecast(
    historical_demand,
) -> float:
    """
    Forecast daily demand using the
    average of the most recent 7 days.
    """

    if len(historical_demand) == 0:
        return 0.0

    recent_demand = historical_demand[-7:]

    return float(
        recent_demand.mean()
    )


def ewma_forecast(
    historical_demand,
    alpha: float = 0.3,
) -> float:
    """
    Forecast daily demand using
    Exponentially Weighted Moving Average.

    Higher alpha gives more importance
    to recent demand.
    """

    if len(historical_demand) == 0:
        return 0.0

    series = pd.Series(
        historical_demand
    )

    forecast = (
        series
        .ewm(
            alpha=alpha,
            adjust=False,
        )
        .mean()
        .iloc[-1]
    )

    return float(
        forecast
    )


def forecast_demand(
    daily_demand: pd.DataFrame,
    forecast_days: int = 7,
    alpha: float = 0.3,
) -> dict:
    """
    Generate a 7-day demand forecast
    using EWMA.

    This is the original baseline forecast
    function used earlier in the project.
    """

    if daily_demand.empty:

        return {
            "forecast_daily_demand": 0.0,
            "forecast_total_demand": 0.0,
            "forecast_days": forecast_days,
        }

    demand = (
        daily_demand["quantity"]
        .astype(float)
    )

    ewma_demand = (
        demand
        .ewm(
            alpha=alpha,
            adjust=False,
        )
        .mean()
        .iloc[-1]
    )

    forecast_daily = max(
        0.0,
        float(ewma_demand),
    )

    forecast_total = (
        forecast_daily
        * forecast_days
    )

    return {
        "forecast_daily_demand": round(
            forecast_daily,
            2,
        ),

        "forecast_total_demand": round(
            forecast_total,
            2,
        ),

        "forecast_days": forecast_days,
    }