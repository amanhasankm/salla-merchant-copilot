import pandas as pd
import numpy as np

from app.services.demand_forecaster import (
    prepare_daily_demand,
    forecast_demand,
)


def calculate_mae(
    actual,
    predicted,
):
    """
    Mean Absolute Error.
    Lower is better.
    """

    actual = np.array(actual)
    predicted = np.array(predicted)

    return np.mean(
        np.abs(actual - predicted)
    )


def calculate_rmse(
    actual,
    predicted,
):
    """
    Root Mean Squared Error.
    Lower is better.
    """

    actual = np.array(actual)
    predicted = np.array(predicted)

    return np.sqrt(
        np.mean(
            (actual - predicted) ** 2
        )
    )


def calculate_mape(
    actual,
    predicted,
):
    """
    Mean Absolute Percentage Error.

    Zero actual values are ignored because
    percentage error is undefined for zero.
    """

    actual = np.array(actual)
    predicted = np.array(predicted)

    mask = actual != 0

    if not np.any(mask):
        return 0.0

    return np.mean(
        np.abs(
            (
                actual[mask]
                - predicted[mask]
            )
            / actual[mask]
        )
    ) * 100


def seven_day_average_forecast(
    historical_demand,
):
    """
    Simple baseline forecast.

    Uses the average demand from the
    previous 7 days.
    """

    if len(historical_demand) == 0:
        return 0.0

    recent = historical_demand[
        -7:
    ]

    return float(
        recent.mean()
    )


def ewma_forecast(
    historical_demand,
    alpha=0.3,
):
    """
    EWMA forecast using historical demand.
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


def evaluate_product_forecast(
    daily_demand: pd.DataFrame,
    forecast_days: int = 7,
    min_history_days: int = 60,
    step_days: int = 7,
    alpha: float = 0.3,
):
    """
    Backtest forecasting models for one product.

    We repeatedly pretend that we are in the past,
    forecast the next 7 days, and compare against
    the actual demand.
    """

    if daily_demand.empty:
        return pd.DataFrame()

    demand = daily_demand.copy()

    demand["date"] = pd.to_datetime(
        demand["date"]
    )

    demand = (
        demand
        .sort_values("date")
        .reset_index(drop=True)
    )

    results = []

    total_days = len(demand)

    # -------------------------------------------------
    # Walk forward through historical data
    # -------------------------------------------------

    for cutoff in range(
        min_history_days,
        total_days - forecast_days + 1,
        step_days,
    ):

        historical = (
            demand
            .iloc[:cutoff]
            ["quantity"]
            .astype(float)
            .values
        )

        future = (
            demand
            .iloc[
                cutoff:
                cutoff + forecast_days
            ]
            ["quantity"]
            .astype(float)
            .values
        )

        # ---------------------------------------------
        # Baseline: 7-day average
        # ---------------------------------------------

        baseline_daily = (
            seven_day_average_forecast(
                historical
            )
        )

        baseline_prediction = np.repeat(
            baseline_daily,
            forecast_days,
        )

        # ---------------------------------------------
        # EWMA
        # ---------------------------------------------

        ewma_daily = (
            ewma_forecast(
                historical,
                alpha=alpha,
            )
        )

        ewma_prediction = np.repeat(
            ewma_daily,
            forecast_days,
        )

        # ---------------------------------------------
        # Errors
        # ---------------------------------------------

        baseline_mae = calculate_mae(
            future,
            baseline_prediction,
        )

        baseline_rmse = calculate_rmse(
            future,
            baseline_prediction,
        )

        baseline_mape = calculate_mape(
            future,
            baseline_prediction,
        )

        ewma_mae = calculate_mae(
            future,
            ewma_prediction,
        )

        ewma_rmse = calculate_rmse(
            future,
            ewma_prediction,
        )

        ewma_mape = calculate_mape(
            future,
            ewma_prediction,
        )

        results.append(
            {
                "forecast_start": demand.iloc[
                    cutoff
                ]["date"],

                "actual_total_demand": float(
                    future.sum()
                ),

                "baseline_daily_forecast": round(
                    baseline_daily,
                    2,
                ),

                "baseline_7d_forecast": round(
                    baseline_prediction.sum(),
                    2,
                ),

                "baseline_mae": round(
                    baseline_mae,
                    4,
                ),

                "baseline_rmse": round(
                    baseline_rmse,
                    4,
                ),

                "baseline_mape": round(
                    baseline_mape,
                    2,
                ),

                "ewma_daily_forecast": round(
                    ewma_daily,
                    2,
                ),

                "ewma_7d_forecast": round(
                    ewma_prediction.sum(),
                    2,
                ),

                "ewma_mae": round(
                    ewma_mae,
                    4,
                ),

                "ewma_rmse": round(
                    ewma_rmse,
                    4,
                ),

                "ewma_mape": round(
                    ewma_mape,
                    2,
                ),
            }
        )

    return pd.DataFrame(
        results
    )


def summarize_forecast_performance(
    evaluation_results: pd.DataFrame,
):
    """
    Summarize average forecasting performance.
    """

    if evaluation_results.empty:
        return {}

    baseline_mae = (
        evaluation_results[
            "baseline_mae"
        ].mean()
    )

    baseline_rmse = (
        evaluation_results[
            "baseline_rmse"
        ].mean()
    )

    baseline_mape = (
        evaluation_results[
            "baseline_mape"
        ].mean()
    )

    ewma_mae = (
        evaluation_results[
            "ewma_mae"
        ].mean()
    )

    ewma_rmse = (
        evaluation_results[
            "ewma_rmse"
        ].mean()
    )

    ewma_mape = (
        evaluation_results[
            "ewma_mape"
        ].mean()
    )

    # -------------------------------------------------
    # Determine which model wins
    # -------------------------------------------------

    if ewma_mae < baseline_mae:
        winner = "EWMA"

    else:
        winner = "7-day average"


    return {
        "baseline_mae": round(
            baseline_mae,
            4,
        ),

        "baseline_rmse": round(
            baseline_rmse,
            4,
        ),

        "baseline_mape": round(
            baseline_mape,
            2,
        ),

        "ewma_mae": round(
            ewma_mae,
            4,
        ),

        "ewma_rmse": round(
            ewma_rmse,
            4,
        ),

        "ewma_mape": round(
            ewma_mape,
            2,
        ),

        "winner": winner,
    }