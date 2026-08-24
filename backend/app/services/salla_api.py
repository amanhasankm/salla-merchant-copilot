import requests


SALLA_API_BASE_URL = (
    "https://api.salla.dev/admin/v2"
)


# -----------------------------------------------------
# Generic authenticated GET request
# -----------------------------------------------------

def salla_get(
    access_token: str,
    endpoint: str,
    params: dict | None = None,
) -> dict:

    if not access_token:
        raise ValueError(
            "Salla access token is missing."
        )

    url = (
        f"{SALLA_API_BASE_URL}"
        f"{endpoint}"
    )

    headers = {
        "Authorization": (
            f"Bearer {access_token}"
        ),
        "Accept": "application/json",
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=30,
    )

    if not response.ok:

        raise RuntimeError(
            "Salla API request failed: "
            f"HTTP {response.status_code} - "
            f"{response.text}"
        )

    return response.json()


# -----------------------------------------------------
# Get products
# -----------------------------------------------------

def get_products(
    access_token: str,
    page: int = 1,
    per_page: int = 50,
    keyword: str | None = None,
    status: str | None = None,
) -> dict:

    params = {
        "page": page,
        "per_page": per_page,
    }

    if keyword:
        params["keyword"] = keyword

    if status:
        params["status"] = status

    return salla_get(
        access_token=access_token,
        endpoint="/products",
        params=params,
    )


# -----------------------------------------------------
# Get a single product
# -----------------------------------------------------

def get_product(
    access_token: str,
    product_id: int,
) -> dict:

    return salla_get(
        access_token=access_token,
        endpoint=f"/products/{product_id}",
    )