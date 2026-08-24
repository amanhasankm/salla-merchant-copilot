import pandas as pd

from app.services.demand_forecaster import (
    prepare_daily_demand,
)

from app.services.forecast_evaluator import (
    evaluate_product_forecast,
    summarize_forecast_performance,
)


def select_best_forecast_model(
    daily_demand: pd.DataFrame,
    forecast_days: int = 7,
    min_history_days: int = 60,
    step_days: int = 7,
    alpha: float = 0.3,
) -> dict:
    """
    Select the forecasting method with the
    lowest historical MAE.

    Models currently evaluated:

    1. 7-day moving average
    2. EWMA
    """

    evaluation = evaluate_product_forecast(
        daily_demand=daily_demand,
        forecast_days=forecast_days,
        min_history_days=min_history_days,
        step_days=step_days,
        alpha=alpha,
    )

    if evaluation.empty:

        return {
            "best_model": None,
            "baseline_mae": None,
            "ewma_mae": None,
        }

    summary = summarize_forecast_performance(
        evaluation
    )

    baseline_mae = float(
        summary["baseline_mae"]
    )

    ewma_mae = float(
        summary["ewma_mae"]
    )

    if ewma_mae < baseline_mae:

        best_model = "EWMA"

    else:

        best_model = "7-day average"

    return {
        "best_model": best_model,
        "baseline_mae": round(
            baseline_mae,
            4,
        ),
        "ewma_mae": round(
            ewma_mae,
            4,
        ),
        "baseline_rmse": round(
            float(
                summary["baseline_rmse"]
            ),
            4,
        ),
        "ewma_rmse": round(
            float(
                summary["ewma_rmse"]
            ),
            4,
        ),
    }