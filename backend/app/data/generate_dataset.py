import os
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

SEED = 42

random.seed(SEED)
np.random.seed(SEED)

NUM_PRODUCTS = 100
NUM_CUSTOMERS = 500
NUM_ORDERS = 10_000
NUM_DAYS = 180

OUTPUT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "..",
    "..",
    "datasets",
)

OUTPUT_DIR = os.path.abspath(OUTPUT_DIR)

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ---------------------------------------------------------
# Product data
# ---------------------------------------------------------

categories = {
    "Electronics": [
        "Wireless Earbuds",
        "Bluetooth Speaker",
        "Smart Watch",
        "Power Bank",
        "Phone Stand",
    ],
    "Fashion": [
        "Abaya",
        "Cotton Shirt",
        "Premium Hoodie",
        "Leather Bag",
        "Running Shoes",
    ],
    "Beauty": [
        "Face Serum",
        "Moisturizer",
        "Perfume",
        "Hair Oil",
        "Sunscreen",
    ],
    "Home": [
        "Coffee Maker",
        "Table Lamp",
        "Storage Box",
        "Cushion Set",
        "Kitchen Organizer",
    ],
    "Food": [
        "Premium Coffee Beans",
        "Dates Box",
        "Dark Chocolate",
        "Honey",
        "Mixed Nuts",
    ],
}

products = []

product_id = 1

for category, names in categories.items():
    for name in names:
        for variant in range(1, 5):
            price = round(random.uniform(30, 500), 2)
            cost = round(price * random.uniform(0.35, 0.70), 2)

            products.append(
                {
                    "product_id": product_id,
                    "name": f"{name} {variant}",
                    "category": category,
                    "price": price,
                    "cost": cost,
                    "current_stock": random.randint(20, 500),
                }
            )

            product_id += 1

products_df = pd.DataFrame(products)

# Ensure exactly NUM_PRODUCTS
products_df = products_df.head(NUM_PRODUCTS)


# ---------------------------------------------------------
# Customers
# ---------------------------------------------------------

customers = []

start_date = datetime.now() - timedelta(days=NUM_DAYS)

for customer_id in range(1, NUM_CUSTOMERS + 1):

    created_at = start_date + timedelta(
        days=random.randint(0, NUM_DAYS - 1)
    )

    customers.append(
        {
            "customer_id": customer_id,
            "name": f"Customer {customer_id}",
            "created_at": created_at.date(),
        }
    )

customers_df = pd.DataFrame(customers)


# ---------------------------------------------------------
# Special scenarios
# ---------------------------------------------------------

# These products will contain intentional patterns.
STOCKOUT_PRODUCT = 1
DECLINING_PRODUCT = 2
GROWING_PRODUCT = 3
NORMAL_PRODUCT = 4

# These customers will have intentionally unusual behavior.
AT_RISK_CUSTOMERS = set(range(1, 21))


# ---------------------------------------------------------
# Orders
# ---------------------------------------------------------

orders = []
order_items = []

order_id = 1
order_item_id = 1

product_weights = np.ones(NUM_PRODUCTS)

# Make a few products naturally more popular.
product_weights[STOCKOUT_PRODUCT - 1] = 5
product_weights[DECLINING_PRODUCT - 1] = 3
product_weights[GROWING_PRODUCT - 1] = 4
product_weights[NORMAL_PRODUCT - 1] = 2

product_probabilities = product_weights / product_weights.sum()

for i in range(NUM_ORDERS):

    order_date = start_date + timedelta(
        days=random.randint(0, NUM_DAYS - 1),
        seconds=random.randint(0, 86399),
    )

    customer_id = random.randint(1, NUM_CUSTOMERS)

    num_items = random.randint(1, 4)

    selected_products = np.random.choice(
        products_df["product_id"].values,
        size=num_items,
        replace=False,
        p=product_probabilities,
    )

    total_amount = 0

    for selected_product in selected_products:

        product = products_df[
            products_df["product_id"] == selected_product
        ].iloc[0]

        days_from_start = (order_date - start_date).days

        # -------------------------------------------------
        # Scenario 1: Stockout product
        # Demand increases over time.
        # -------------------------------------------------

        if selected_product == STOCKOUT_PRODUCT:

            if days_from_start > 120:
                quantity = random.randint(2, 5)
            elif days_from_start > 80:
                quantity = random.randint(1, 4)
            else:
                quantity = random.randint(1, 2)

        # -------------------------------------------------
        # Scenario 2: Declining product
        # Demand decreases in the last 60 days.
        # -------------------------------------------------

        elif selected_product == DECLINING_PRODUCT:

            if days_from_start > 120:
                # Much lower demand
                if random.random() < 0.60:
                    continue

                quantity = 1
            else:
                quantity = random.randint(1, 3)

        # -------------------------------------------------
        # Scenario 3: Growing product
        # Demand increases significantly.
        # -------------------------------------------------

        elif selected_product == GROWING_PRODUCT:

            if days_from_start > 120:
                quantity = random.randint(2, 5)
            else:
                quantity = random.randint(1, 2)

        # -------------------------------------------------
        # Scenario 4: Normal product
        # Stable demand.
        # -------------------------------------------------

        else:
            quantity = random.randint(1, 2)

        unit_price = product["price"]
        item_total = quantity * unit_price

        total_amount += item_total

        order_items.append(
            {
                "order_item_id": order_item_id,
                "order_id": order_id,
                "product_id": int(selected_product),
                "quantity": quantity,
                "unit_price": unit_price,
            }
        )

        order_item_id += 1

    # Occasionally create cancelled orders.
    status = "completed"

    if random.random() < 0.05:
        status = "cancelled"

    if total_amount == 0:
        continue

    orders.append(
        {
            "order_id": order_id,
            "customer_id": customer_id,
            "order_date": order_date,
            "total_amount": round(total_amount, 2),
            "status": status,
        }
    )

    order_id += 1


orders_df = pd.DataFrame(orders)
order_items_df = pd.DataFrame(order_items)

# ---------------------------------------------------------
# Inventory history
# ---------------------------------------------------------

inventory_history = []

for _, product in products_df.iterrows():

    product_id = int(product["product_id"])

    # -----------------------------------------------------
    # Product #1 — Stockout Risk Scenario
    # -----------------------------------------------------

    if product_id == STOCKOUT_PRODUCT:

        starting_stock = 900
        target_stock = 100

        for day in range(NUM_DAYS):

            date = start_date + timedelta(days=day)

            progress = day / (NUM_DAYS - 1)

            quantity = round(
                starting_stock
                - (starting_stock - target_stock) * progress
            )

            inventory_history.append(
                {
                    "product_id": product_id,
                    "date": date.date(),
                    "quantity": quantity,
                }
            )

    # -----------------------------------------------------
    # Product #2 — Declining Product
    # -----------------------------------------------------

    elif product_id == DECLINING_PRODUCT:

        starting_stock = 400

        for day in range(NUM_DAYS):

            date = start_date + timedelta(days=day)

            quantity = max(
                80,
                starting_stock - int(day * 0.8),
            )

            inventory_history.append(
                {
                    "product_id": product_id,
                    "date": date.date(),
                    "quantity": quantity,
                }
            )

    # -----------------------------------------------------
    # Product #3 — Growth Opportunity
    #
    # Demand increases rapidly and inventory falls faster.
    # -----------------------------------------------------

    elif product_id == GROWING_PRODUCT:

        starting_stock = 700

        for day in range(NUM_DAYS):

            date = start_date + timedelta(days=day)

            if day < 90:
                daily_usage = 5
            elif day < 120:
                daily_usage = 10
            else:
                daily_usage = 18

            quantity = max(
                20,
                starting_stock - int(
                    daily_usage * day * 0.55
                ),
            )

            inventory_history.append(
                {
                    "product_id": product_id,
                    "date": date.date(),
                    "quantity": quantity,
                }
            )

    # -----------------------------------------------------
    # Product #4 — Normal Product
    #
    # Stable demand and healthy inventory.
    # -----------------------------------------------------

    elif product_id == NORMAL_PRODUCT:

        starting_stock = 300

        for day in range(NUM_DAYS):

            date = start_date + timedelta(days=day)

            quantity = max(
                100,
                starting_stock - int(day * 0.35),
            )

            inventory_history.append(
                {
                    "product_id": product_id,
                    "date": date.date(),
                    "quantity": quantity,
                }
            )

    # -----------------------------------------------------
    # Other products
    # -----------------------------------------------------

    else:

        starting_stock = random.randint(250, 500)

        for day in range(NUM_DAYS):

            date = start_date + timedelta(days=day)

            daily_usage = random.uniform(0.2, 1.0)

            quantity = max(
                30,
                starting_stock - int(
                    daily_usage * day
                ),
            )

            inventory_history.append(
                {
                    "product_id": product_id,
                    "date": date.date(),
                    "quantity": quantity,
                }
            )


inventory_df = pd.DataFrame(inventory_history)


# ---------------------------------------------------------
# Reviews
# ---------------------------------------------------------

positive_reviews = [
    "Great product and fast delivery.",
    "Very good quality.",
    "Excellent product.",
    "Highly recommended.",
    "Really happy with my purchase.",
]

neutral_reviews = [
    "Product is okay.",
    "Average quality.",
    "It is fine for the price.",
    "Nothing special.",
]

negative_reviews = [
    "Quality was disappointing.",
    "Not as expected.",
    "Product quality has declined.",
    "I expected better.",
    "Not satisfied with the purchase.",
]

reviews = []

review_id = 1

for _ in range(1500):

    product_id = random.randint(1, NUM_PRODUCTS)

    # The declining product gets increasingly negative reviews.
    if product_id == DECLINING_PRODUCT:

        if random.random() < 0.65:
            rating = random.choice([1, 2, 3])
            review_text = random.choice(negative_reviews)
        else:
            rating = random.choice([4, 5])
            review_text = random.choice(positive_reviews)

    else:

        rating = random.choices(
            [1, 2, 3, 4, 5],
            weights=[2, 4, 8, 30, 56],
        )[0]

        if rating <= 2:
            review_text = random.choice(negative_reviews)
        elif rating == 3:
            review_text = random.choice(neutral_reviews)
        else:
            review_text = random.choice(positive_reviews)

    review_date = start_date + timedelta(
        days=random.randint(0, NUM_DAYS - 1)
    )

    reviews.append(
        {
            "review_id": review_id,
            "product_id": product_id,
            "rating": rating,
            "review_text": review_text,
            "date": review_date.date(),
        }
    )

    review_id += 1


reviews_df = pd.DataFrame(reviews)


# ---------------------------------------------------------
# Save datasets
# ---------------------------------------------------------

products_df.to_csv(
    os.path.join(OUTPUT_DIR, "products.csv"),
    index=False,
)

customers_df.to_csv(
    os.path.join(OUTPUT_DIR, "customers.csv"),
    index=False,
)

orders_df.to_csv(
    os.path.join(OUTPUT_DIR, "orders.csv"),
    index=False,
)

order_items_df.to_csv(
    os.path.join(OUTPUT_DIR, "order_items.csv"),
    index=False,
)

inventory_df.to_csv(
    os.path.join(OUTPUT_DIR, "inventory_history.csv"),
    index=False,
)

reviews_df.to_csv(
    os.path.join(OUTPUT_DIR, "reviews.csv"),
    index=False,
)


# ---------------------------------------------------------
# Summary
# ---------------------------------------------------------

print("\n======================================")
print(" Salla Synthetic Dataset Generated")
print("======================================")

print(f"Products:          {len(products_df):,}")
print(f"Customers:         {len(customers_df):,}")
print(f"Orders:            {len(orders_df):,}")
print(f"Order items:       {len(order_items_df):,}")
print(f"Inventory records: {len(inventory_df):,}")
print(f"Reviews:           {len(reviews_df):,}")

print("\nSpecial scenarios:")
print(f"Stockout product:    #{STOCKOUT_PRODUCT}")
print(f"Declining product:   #{DECLINING_PRODUCT}")
print(f"Growing product:     #{GROWING_PRODUCT}")
print(f"Normal product:      #{NORMAL_PRODUCT}")

print(f"\nDataset location:")
print(OUTPUT_DIR)

print("\nDone!")