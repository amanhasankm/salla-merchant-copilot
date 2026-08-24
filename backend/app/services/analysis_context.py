import pandas as pd


def get_analysis_date(
    orders: pd.DataFrame,
    inventory: pd.DataFrame,
):
    """
    Determine the latest date available across
    sales and inventory data.

    The analysis date is the latest date for
    which our system has data.
    """

    orders = orders.copy()
    inventory = inventory.copy()

    orders["order_date"] = pd.to_datetime(
        orders["order_date"]
    )

    inventory["date"] = pd.to_datetime(
        inventory["date"]
    )

    latest_order_date = (
        orders["order_date"].max()
    )

    latest_inventory_date = (
        inventory["date"].max()
    )

    analysis_date = max(
        latest_order_date,
        latest_inventory_date,
    )

    return pd.Timestamp(
        analysis_date
    ).normalize()