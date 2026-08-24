import pandas as pd

from app.services.salla_oauth import salla_get


# -----------------------------------------------------
# Fetch all Salla products
# -----------------------------------------------------

def fetch_all_products(
    access_token: str,
    max_pages: int = 20,
    per_page: int = 50,
) -> list[dict]:

    products = []

    for page in range(1, max_pages + 1):

        response = salla_get(
            endpoint="/products",
            access_token=access_token,
            params={
                "page": page,
                "per_page": per_page,
            },
        )

        page_products = response.get(
            "data",
            [],
        )

        if not isinstance(
            page_products,
            list,
        ):
            break

        if not page_products:
            break

        products.extend(
            page_products
        )

        print(
            f"Salla products page {page}: "
            f"{len(page_products)}"
        )

        if len(page_products) < per_page:
            break

    print(
        f"Total Salla products: "
        f"{len(products)}"
    )

    return products


# -----------------------------------------------------
# Products DataFrame
# -----------------------------------------------------

def build_products_dataframe(
    products: list[dict],
) -> pd.DataFrame:

    rows = []

    for product in products:

        product_id = product.get(
            "id"
        )

        if not product_id:
            continue

        price_data = product.get(
            "price"
        )

        if isinstance(
            price_data,
            dict,
        ):
            price = price_data.get(
                "amount",
                0,
            )
        else:
            price = price_data

        try:
            price = float(
                price or 0
            )
        except Exception:
            price = 0.0

        rows.append(
            {
                "product_id": int(
                    product_id
                ),

                "name": product.get(
                    "name",
                    "Unknown Product",
                ),

                "category": product.get(
                    "type",
                    "product",
                ),

                "price": price,

                "sku": product.get(
                    "sku"
                ),

                "status": product.get(
                    "status"
                ),

                "is_available": product.get(
                    "is_available"
                ),
            }
        )

    return pd.DataFrame(
        rows,
        columns=[
            "product_id",
            "name",
            "category",
            "price",
            "sku",
            "status",
            "is_available",
        ],
    )


# -----------------------------------------------------
# Fetch all Salla orders
# -----------------------------------------------------

def fetch_all_orders(
    access_token: str,
    max_pages: int = 20,
    per_page: int = 50,
) -> list[dict]:

    orders = []

    for page in range(1, max_pages + 1):

        response = salla_get(
            endpoint="/orders",
            access_token=access_token,
            params={
                "page": page,
                "per_page": per_page,
            },
        )

        page_orders = response.get(
            "data",
            [],
        )

        if not isinstance(
            page_orders,
            list,
        ):
            break

        if not page_orders:
            break

        orders.extend(
            page_orders
        )

        print(
            f"Salla orders page {page}: "
            f"{len(page_orders)}"
        )

        if len(page_orders) < per_page:
            break

    print(
        f"Total Salla orders: "
        f"{len(orders)}"
    )

    return orders


# -----------------------------------------------------
# Orders DataFrame
# -----------------------------------------------------

def build_orders_dataframe(
    orders: list[dict],
) -> pd.DataFrame:

    rows = []

    for order in orders:

        order_id = order.get(
            "id"
        )

        if not order_id:
            continue

        date_data = order.get(
            "date"
        )

        if isinstance(
            date_data,
            dict,
        ):
            order_date = date_data.get(
                "date"
            )
        else:
            order_date = date_data

        status_data = order.get(
            "status"
        )

        if isinstance(
            status_data,
            dict,
        ):
            status = status_data.get(
                "slug"
            )

            status_name = status_data.get(
                "name"
            )
        else:
            status = status_data
            status_name = status_data

        total_data = order.get(
            "total"
        )

        if isinstance(
            total_data,
            dict,
        ):
            total_amount = total_data.get(
                "amount",
                0,
            )
        else:
            total_amount = 0

        try:
            total_amount = float(
                total_amount or 0
            )
        except Exception:
            total_amount = 0.0

        rows.append(
            {
                "order_id": int(
                    order_id
                ),

                "order_date": order_date,

                "status": status,

                "status_name": status_name,

                "total_amount": total_amount,
            }
        )

    return pd.DataFrame(
        rows,
        columns=[
            "order_id",
            "order_date",
            "status",
            "status_name",
            "total_amount",
        ],
    )


# -----------------------------------------------------
# Order Items DataFrame
#
# Salla order-item response may provide SKU but
# not product_id.
#
# Therefore:
#
# Salla product SKU
#        ↓
# SKU → product_id mapping
#        ↓
# order item SKU
#        ↓
# actual product_id
# -----------------------------------------------------

def build_order_items_dataframe(
    access_token: str,
    orders: list[dict],
    products: list[dict],
) -> pd.DataFrame:

    rows = []

    # -------------------------------------------------
    # Build SKU → product_id mapping
    # -------------------------------------------------

    sku_to_product_id = {}

    for product in products:

        product_id = product.get(
            "id"
        )

        sku = product.get(
            "sku"
        )

        if (
            product_id is None
            or not sku
        ):
            continue

        sku_to_product_id[
            str(sku)
        ] = int(
            product_id
        )

    print(
        f"SKU mappings created: "
        f"{len(sku_to_product_id)}"
    )

    # -------------------------------------------------
    # Fetch order items
    # -------------------------------------------------

    for order in orders:

        order_id = order.get(
            "id"
        )

        if not order_id:
            continue

        print(
            f"Fetching items for Salla order "
            f"{order_id}..."
        )

        response = salla_get(
            endpoint="/orders/items",
            access_token=access_token,
            params={
                "order_id": order_id,
            },
        )

        items = response.get(
            "data",
            [],
        )

        if not isinstance(
            items,
            list,
        ):
            continue

        print(
            f"Items returned for order "
            f"{order_id}: {len(items)}"
        )

        for item in items:

            # -----------------------------------------
            # SKU
            # -----------------------------------------

            sku = item.get(
                "sku"
            )

            if sku is not None:
                sku = str(
                    sku
                )

            # -----------------------------------------
            # Map SKU → real product ID
            # -----------------------------------------

            product_id = (
                sku_to_product_id.get(
                    sku
                )
            )

            # -----------------------------------------
            # Quantity
            # -----------------------------------------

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

            # -----------------------------------------
            # Add row
            # -----------------------------------------

            rows.append(
                {
                    "order_id": int(
                        order_id
                    ),

                    "product_id": product_id,

                    "quantity": quantity,

                    "product_name": item.get(
                        "name"
                    ),

                    "sku": sku,
                }
            )

    return pd.DataFrame(
        rows,
        columns=[
            "order_id",
            "product_id",
            "quantity",
            "product_name",
            "sku",
        ],
    )


# -----------------------------------------------------
# Inventory DataFrame
# -----------------------------------------------------

def build_inventory_dataframe(
    products: list[dict],
) -> pd.DataFrame:

    rows = []

    # Use today's date for the inventory snapshot.
    inventory_date = (
        pd.Timestamp.now()
        .normalize()
    )

    for product in products:

        product_id = product.get(
            "id"
        )

        if not product_id:
            continue

        quantity = product.get(
            "quantity"
        )

        # -------------------------------------------------
        # IMPORTANT:
        # quantity=None means inventory is unknown.
        # Do NOT convert it to zero.
        # -------------------------------------------------

        if quantity is None:
            continue

        try:
            quantity = float(
                quantity
            )
        except Exception:
            continue

        rows.append(
            {
                "product_id": int(
                    product_id
                ),

                "date": inventory_date,

                "quantity": quantity,
            }
        )

    return pd.DataFrame(
        rows,
        columns=[
            "product_id",
            "date",
            "quantity",
        ],
    )


# -----------------------------------------------------
# Build all four DataFrames
# required by merchant_forecast_pipeline.py
# -----------------------------------------------------

def build_salla_ml_data(
    access_token: str,
    max_pages: int = 20,
    per_page: int = 50,
) -> dict[str, pd.DataFrame]:

    # -------------------------------------------------
    # PRODUCTS
    # -------------------------------------------------

    print(
        "Fetching Salla products..."
    )

    products = fetch_all_products(
        access_token=access_token,
        max_pages=max_pages,
        per_page=per_page,
    )

    # -------------------------------------------------
    # ORDERS
    # -------------------------------------------------

    print(
        "Fetching Salla orders..."
    )

    orders = fetch_all_orders(
        access_token=access_token,
        max_pages=max_pages,
        per_page=per_page,
    )

    # -------------------------------------------------
    # PRODUCTS DATAFRAME
    # -------------------------------------------------

    products_df = (
        build_products_dataframe(
            products
        )
    )

    # -------------------------------------------------
    # ORDERS DATAFRAME
    # -------------------------------------------------

    orders_df = (
        build_orders_dataframe(
            orders
        )
    )

    # -------------------------------------------------
    # ORDER ITEMS DATAFRAME
    #
    # IMPORTANT:
    # Pass BOTH orders and products.
    # -------------------------------------------------

    order_items_df = (
        build_order_items_dataframe(
            access_token=access_token,
            orders=orders,
            products=products,
        )
    )

    # -------------------------------------------------
    # INVENTORY DATAFRAME
    # -------------------------------------------------

    inventory_df = (
        build_inventory_dataframe(
            products
        )
    )

    # -------------------------------------------------
    # Return all ML datasets
    # -------------------------------------------------

    return {
        "products": products_df,

        "orders": orders_df,

        "order_items": order_items_df,

        "inventory": inventory_df,
    }