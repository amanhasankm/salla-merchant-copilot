from datetime import datetime

from app.services.salla_oauth import salla_get


# -----------------------------------------------------
# Get one page of orders
# -----------------------------------------------------

def get_orders(
    access_token: str,
    page: int = 1,
    per_page: int = 30,
) -> dict:

    return salla_get(
        access_token=access_token,
        endpoint="/orders",
        params={
            "page": page,
            "per_page": per_page,
        },
    )


# -----------------------------------------------------
# Extract orders
# -----------------------------------------------------

def extract_orders(
    response: dict,
) -> list[dict]:

    data = response.get("data", [])

    if isinstance(data, list):
        return data

    return []


# -----------------------------------------------------
# Check whether an order should count as demand
# -----------------------------------------------------

def is_valid_demand_order(
    order: dict,
) -> bool:

    status = order.get("status") or {}

    if isinstance(status, dict):

        slug = str(
            status.get("slug", "")
        ).lower()

    else:

        slug = str(
            status
        ).lower()

    # -------------------------------------------------
    # Explicitly rejected statuses
    # -------------------------------------------------

    excluded_statuses = {
        "cancelled",
        "canceled",
        "under_review",
        "pending",
        "payment_pending",
        "refunded",
        "returned",
    }

    if slug in excluded_statuses:
        return False

    # -------------------------------------------------
    # If Salla marks an order as cancelled
    # -------------------------------------------------

    if order.get("can_cancel") is True:
        # This does NOT automatically mean invalid.
        # Some valid orders can still be cancellable.
        pass

    return True


# -----------------------------------------------------
# Extract order date
# -----------------------------------------------------

def extract_order_date(
    order: dict,
) -> str | None:

    date_data = order.get("date")

    if isinstance(date_data, dict):

        date_value = date_data.get(
            "date"
        )

    else:

        date_value = date_data

    if not date_value:

        date_value = order.get(
            "created_at"
        )

    if not date_value:
        return None

    try:

        parsed = datetime.fromisoformat(
            str(date_value).replace(
                "Z",
                "+00:00",
            )
        )

        return parsed.date().isoformat()

    except Exception:

        return str(
            date_value
        )[:10]


# -----------------------------------------------------
# Get complete items for an order
# -----------------------------------------------------

def get_order_items(
    access_token: str,
    order_id: int,
) -> list[dict]:

    response = salla_get(
        access_token=access_token,
        endpoint="/orders/items",
        params={
            "order_id": order_id,
        },
    )

    data = response.get(
        "data",
        [],
    )

    if isinstance(data, list):
        return data

    return []


# -----------------------------------------------------
# Extract product ID from order item
# -----------------------------------------------------

def extract_product_id(
    item: dict,
):

    product_id = item.get(
        "product_id"
    )

    if product_id:
        return product_id

    product = item.get(
        "product"
    )

    if isinstance(product, dict):

        return product.get(
            "id"
        )

    return None


# -----------------------------------------------------
# Convert orders into demand records
# -----------------------------------------------------

def orders_to_demand_records(
    orders: list[dict],
    access_token: str,
) -> list[dict]:

    records = []

    for order in orders:

        # -------------------------------------------------
        # Ignore cancelled / non-demand orders
        # -------------------------------------------------

        if not is_valid_demand_order(
            order
        ):
            continue

        order_id = order.get(
            "id"
        )

        if not order_id:
            continue

        order_date = extract_order_date(
            order
        )

        if not order_date:
            continue

        # -------------------------------------------------
        # Get complete order items
        # -------------------------------------------------

        try:

            items = get_order_items(
                access_token=access_token,
                order_id=int(order_id),
            )

        except Exception as error:

            print(
                f"Failed to get items for "
                f"order {order_id}: {error}"
            )

            continue

        # -------------------------------------------------
        # Process items
        # -------------------------------------------------

        for item in items:

            product_id = (
                extract_product_id(
                    item
                )
            )

            if not product_id:
                continue

            quantity = item.get(
                "quantity",
                0,
            )

            try:

                quantity = float(
                    quantity
                )

            except Exception:

                quantity = 0.0

            if quantity <= 0:
                continue

            records.append(
                {
                    "date": order_date,
                    "order_id": int(
                        order_id
                    ),
                    "item_id": item.get(
                        "id"
                    ),
                    "product_id": int(
                        product_id
                    ),
                    "sku": item.get(
                        "sku"
                    ),
                    "product_name": item.get(
                        "name"
                    ),
                    "quantity": quantity,
                }
            )

    return records


# -----------------------------------------------------
# Fetch multiple pages of orders
# -----------------------------------------------------

def get_all_orders(
    access_token: str,
    max_pages: int = 10,
    per_page: int = 30,
) -> list[dict]:

    all_orders = []

    for page in range(
        1,
        max_pages + 1,
    ):

        print(
            f"Fetching Salla orders "
            f"page {page}..."
        )

        response = get_orders(
            access_token=access_token,
            page=page,
            per_page=per_page,
        )

        orders = extract_orders(
            response
        )

        if not orders:
            break

        all_orders.extend(
            orders
        )

        # -------------------------------------------------
        # Stop when fewer records than requested are returned
        # -------------------------------------------------

        if len(orders) < per_page:
            break

    print(
        f"Total orders fetched: "
        f"{len(all_orders)}"
    )

    return all_orders


# -----------------------------------------------------
# Fetch all orders and convert them to demand
# -----------------------------------------------------

def build_salla_demand_records(
    access_token: str,
    max_pages: int = 10,
    per_page: int = 30,
) -> list[dict]:

    orders = get_all_orders(
        access_token=access_token,
        max_pages=max_pages,
        per_page=per_page,
    )

    return orders_to_demand_records(
        orders=orders,
        access_token=access_token,
    )