import pandas as pd

from app.services.demand_forecaster import (
    seven_day_average_forecast,
    ewma_forecast,
)


def calculate_forecast_demand(
    daily_demand: pd.DataFrame,
    model: str,
    alpha: float = 0.3,
) -> float:
    """
    Calculate expected daily demand using
    the selected forecasting model.
    """

    if daily_demand.empty:
        return 0.0

    demand = (
        daily_demand["quantity"]
        .astype(float)
        .values
    )

    if model == "EWMA":

        forecast = ewma_forecast(
            demand,
            alpha=alpha,
        )

    elif model == "7-day average":

        forecast = seven_day_average_forecast(
            demand
        )

    else:

        raise ValueError(
            f"Unknown forecasting model: {model}"
        )

    return max(
        0.0,
        float(forecast),
    )


def simulate_inventory(
    current_inventory: float,
    forecast_daily_demand: float,
    start_date,
    max_days: int = 365,
) -> pd.DataFrame:
    """
    Simulate future inventory using the
    forecasted daily demand.

    Returns a daily inventory trajectory.
    """

    current_inventory = float(
        current_inventory
    )

    forecast_daily_demand = float(
        forecast_daily_demand
    )

    start_date = pd.to_datetime(
        start_date
    )

    results = []

    for day in range(max_days + 1):

        date = (
            start_date
            + pd.Timedelta(days=day)
        )

        remaining_inventory = max(
            0.0,
            current_inventory
            - (
                forecast_daily_demand
                * day
            ),
        )

        results.append(
            {
                "date": date,
                "day": day,
                "forecast_demand": round(
                    forecast_daily_demand,
                    2,
                ),
                "projected_inventory": round(
                    remaining_inventory,
                    2,
                ),
            }
        )

        if (
            remaining_inventory <= 0
            and day > 0
        ):
            break

    return pd.DataFrame(
        results
    )


def predict_stockout(
    current_inventory: float,
    forecast_daily_demand: float,
    start_date,
) -> dict:
    """
    Predict when inventory will reach zero.
    """

    if forecast_daily_demand <= 0:

        return {
            "predicted_days_remaining": None,
            "predicted_stockout_date": None,
            "will_stockout": False,
        }

    days_remaining = (
        current_inventory
        / forecast_daily_demand
    )

    stockout_date = (
        pd.to_datetime(start_date)
        + pd.Timedelta(
            days=days_remaining
        )
    )

    return {
        "predicted_days_remaining": round(
            days_remaining,
            2,
        ),

        "predicted_stockout_date": (
            stockout_date.date()
        ),

        "will_stockout": True,
    }


def build_stockout_forecast(
    daily_demand: pd.DataFrame,
    current_inventory: float,
    selected_model: str,
    start_date=None,
    alpha: float = 0.3,
) -> dict:
    """
    Complete stockout forecasting pipeline.

    Steps:

    1. Calculate demand forecast.
    2. Predict stockout timing.
    3. Simulate future inventory.
    """

    if daily_demand.empty:

        return {
            "selected_model": selected_model,
            "forecast_daily_demand": 0.0,
            "forecast_7d_demand": 0.0,
            "predicted_days_remaining": None,
            "predicted_stockout_date": None,
            "will_stockout": False,
            "inventory_trajectory": pd.DataFrame(),
        }

    daily_demand = daily_demand.copy()

    daily_demand["date"] = (
        pd.to_datetime(
            daily_demand["date"]
        )
    )

    daily_demand = (
        daily_demand
        .sort_values("date")
        .reset_index(drop=True)
    )

    # -------------------------------------------------
    # Determine forecast start date
    # -------------------------------------------------

    if start_date is None:

        start_date = (
            daily_demand["date"].max()
        )

    else:

        start_date = pd.to_datetime(
            start_date
        )

    # -------------------------------------------------
    # Calculate forecast
    # -------------------------------------------------

    forecast_daily_demand = (
        calculate_forecast_demand(
            daily_demand=daily_demand,
            model=selected_model,
            alpha=alpha,
        )
    )

    forecast_7d_demand = (
        forecast_daily_demand
        * 7
    )

    # -------------------------------------------------
    # Predict stockout
    # -------------------------------------------------

    stockout_prediction = (
        predict_stockout(
            current_inventory=current_inventory,
            forecast_daily_demand=(
                forecast_daily_demand
            ),
            start_date=start_date,
        )
    )

    # -------------------------------------------------
    # Simulate inventory
    # -------------------------------------------------

    inventory_trajectory = (
        simulate_inventory(
            current_inventory=current_inventory,
            forecast_daily_demand=(
                forecast_daily_demand
            ),
            start_date=start_date,
        )
    )

    return {
        "selected_model": selected_model,

        "forecast_daily_demand": round(
            forecast_daily_demand,
            2,
        ),

        "forecast_7d_demand": round(
            forecast_7d_demand,
            2,
        ),

        "predicted_days_remaining": (
            stockout_prediction[
                "predicted_days_remaining"
            ]
        ),

        "predicted_stockout_date": (
            stockout_prediction[
                "predicted_stockout_date"
            ]
        ),

        "will_stockout": (
            stockout_prediction[
                "will_stockout"
            ]
        ),

        "inventory_trajectory": (
            inventory_trajectory
        ),
    }