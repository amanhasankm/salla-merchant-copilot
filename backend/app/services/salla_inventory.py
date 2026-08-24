import pandas as pd

from app.services.salla_oauth import salla_get


# -----------------------------------------------------
# Get one page of Salla products
# -----------------------------------------------------

def get_salla_products(
    access_token: str,
    page: int = 1,
    per_page: int = 50,
) -> dict:

    return salla_get(
        access_token=access_token,
        endpoint="/products",
        params={
            "page": page,
            "per_page": per_page,
        },
    )


# -----------------------------------------------------
# Extract products from Salla response
# -----------------------------------------------------

def extract_salla_products(
    response: dict,
) -> list[dict]:

    data = response.get(
        "data",
        [],
    )

    if isinstance(data, list):
        return data

    return []


# -----------------------------------------------------
# Normalize products into inventory DataFrame
# -----------------------------------------------------

def normalize_salla_inventory(
    products: list[dict],
) -> pd.DataFrame:

    rows = []

    for product in products:

        product_id = product.get(
            "id"
        )

        if not product_id:
            continue

        # ---------------------------------------------
        # Price
        # ---------------------------------------------

        price_data = product.get(
            "price"
        )

        if isinstance(
            price_data,
            dict,
        ):
            price = price_data.get(
                "amount"
            )
        else:
            price = price_data

        try:
            price = float(
                price or 0
            )
        except Exception:
            price = 0.0

        # ---------------------------------------------
        # Inventory quantity
        # ---------------------------------------------

        quantity = product.get(
            "quantity"
        )

        inventory_known = (
            quantity is not None
        )

        if inventory_known:

            try:
                quantity = float(
                    quantity
                )
            except Exception:
                quantity = None
                inventory_known = False

        # ---------------------------------------------
        # Product availability
        # ---------------------------------------------

        is_available = product.get(
            "is_available"
        )

        # ---------------------------------------------
        # Store normalized product
        # ---------------------------------------------

        rows.append(
            {
                "product_id": int(
                    product_id
                ),

                "product_name": product.get(
                    "name",
                    "Unknown Product",
                ),

                "sku": product.get(
                    "sku"
                ),

                "current_inventory": quantity,

                "inventory_known": (
                    inventory_known
                ),

                "is_available": (
                    is_available
                ),

                "status": product.get(
                    "status"
                ),

                "unit_price": price,
            }
        )

    return pd.DataFrame(
        rows
    )


# -----------------------------------------------------
# Get one-page inventory DataFrame
# -----------------------------------------------------

def get_inventory_dataframe(
    access_token: str,
    page: int = 1,
    per_page: int = 50,
) -> pd.DataFrame:

    response = get_salla_products(
        access_token=access_token,
        page=page,
        per_page=per_page,
    )

    products = extract_salla_products(
        response
    )

    return normalize_salla_inventory(
        products
    )


# -----------------------------------------------------
# Get ALL Salla products
# -----------------------------------------------------

def get_all_salla_products(
    access_token: str,
    max_pages: int = 20,
    per_page: int = 50,
) -> list[dict]:

    all_products = []

    for page in range(
        1,
        max_pages + 1,
    ):

        print(
            f"Fetching Salla products "
            f"page {page}..."
        )

        response = get_salla_products(
            access_token=access_token,
            page=page,
            per_page=per_page,
        )

        products = extract_salla_products(
            response
        )

        if not products:
            break

        all_products.extend(
            products
        )

        print(
            f"Products received on page "
            f"{page}: {len(products)}"
        )

        # If fewer than per_page were returned,
        # this is the last page.
        if len(products) < per_page:
            break

    print(
        f"Total Salla products fetched: "
        f"{len(all_products)}"
    )

    return all_products


# -----------------------------------------------------
# Get complete inventory DataFrame
# -----------------------------------------------------

def get_all_inventory_dataframe(
    access_token: str,
    max_pages: int = 20,
    per_page: int = 50,
) -> pd.DataFrame:

    products = get_all_salla_products(
        access_token=access_token,
        max_pages=max_pages,
        per_page=per_page,
    )

    return normalize_salla_inventory(
        products
    )
