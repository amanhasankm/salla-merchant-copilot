# Salla Merchant Copilot

### AI-powered merchant decision intelligence for Salla stores

> Turning store data into decisions — what to restock, what to promote, what is slowing down, and where the merchant should act next.

---

## Overview

**Salla Merchant Copilot** is a merchant intelligence platform I built around the Salla ecosystem to explore how AI and data-driven decision systems can help online merchants move from **analytics to actionable decisions**.

Instead of only showing merchants dashboards full of numbers, the Copilot analyzes products, orders, inventory and demand signals to answer questions such as:

- Which products are at risk of running out?
- What should the merchant reorder?
- Which products are selling unusually fast?
- Which products are becoming slow-moving?
- Where is inventory becoming excessive?
- Which products deserve promotion?
- Is demand increasing or declining?
- Which products should remain well stocked?
- What should the merchant focus on **today**?

The goal is simple:

> **Don't just tell the merchant what happened. Tell them what they should do next.**

---

## Why I Built This

I wanted to understand the Salla ecosystem beyond simply integrating with an API.

Salla already provides merchants with the infrastructure to operate their stores. I wanted to explore the next layer:

**How can merchant data be transformed into useful decisions?**

That led me to build a decision-oriented intelligence layer that connects store data with:

- demand analysis
- inventory intelligence
- forecasting
- stockout detection
- reorder recommendations
- promotion opportunities
- merchant action prioritization

This project is also a personal exploration of the type of products and engineering problems I would be excited to work on at Salla.

---

# Product Concept

The system follows a simple pipeline:

```text
                    SALLA STORE
                        │
                        ▼
                ┌─────────────────┐
                │   Salla OAuth   │
                │  Authorization  │
                └────────┬────────┘
                         │
                         ▼
                ┌─────────────────┐
                │   Store Data    │
                │                 │
                │ Products        │
                │ Orders          │
                │ Inventory       │
                └────────┬────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │ Data / Feature Layer│
              │                     │
              │ Demand              │
              │ Inventory           │
              │ Sales velocity      │
              │ Forecast features   │
              └──────────┬──────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │ Intelligence Layer │
              │                     │
              │ Forecasting         │
              │ Stockout detection  │
              │ Scenario detection  │
              │ Decision engine     │
              └──────────┬──────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │ Recommendation      │
              │ Engine              │
              │                     │
              │ Reorder             │
              │ Promote             │
              │ Clearance           │
              │ Keep stocked        │
              └──────────┬──────────┘
                         │
                         ▼
                ┌─────────────────┐
                │ Merchant Copilot│
                │                 │
                │ "What should I  │
                │  do today?"     │
                └─────────────────┘

SNAPSHOTS:
<img width="1440" height="775" alt="Screenshot 2026-09-02 at 2 02 48 PM" src="https://github.com/user-attachments/assets/3a44562c-349d-4c3c-9ed8-476173c72dd8" />


# What the Copilot Detects

The system is designed to cover multiple merchant situations rather than assuming every store is healthy.

Inventory Intelligence
🔴 Stockout

Detects products with zero or critically low inventory relative to expected demand.

Example:

Oud Royal Eau de Parfum

16.3 units/day
95 units available
5.8 days of inventory

Recommendation:
Plan replenishment before stock becomes critical.
🟠 Critical Stock

Identifies products whose inventory runway is becoming dangerously short.

The system considers both:

current inventory
expected daily demand

rather than looking at inventory quantity alone.

🟡 Reorder Opportunity

Estimates the quantity required to provide additional demand coverage.

Example:

Current stock: 95
Expected demand: 16.3/day

Recommended action:
Plan replenishment of approximately 343 units.
🟢 Healthy Inventory

Products with sufficient inventory coverage remain in the healthy zone.

The system avoids generating unnecessary reorder recommendations.

📦 Overstock

Detects products where inventory coverage is significantly higher than expected demand.

Instead of recommending additional stock, the system can suggest:

promotions
bundles
cross-selling
clearance strategies
Demand Intelligence

The Copilot also analyzes product-level demand.

It can identify:

🏆 Strong Sellers

Products consistently generating strong demand.

Recommended strategy:

maintain availability
avoid stockouts
feature in campaigns
consider bundles
prioritize replenishment
📈 Demand Spikes

Products experiencing unusually high demand.

Example:

Musk Al Tahara

13.2 units/day
8 days of inventory

Demand is elevated.

Recommendation:
Protect availability and consider replenishing approximately 397 units.
📉 Demand Decline

Products where demand has weakened.

Instead of blindly replenishing inventory, the system can recommend reviewing:

pricing
promotions
product placement
bundles
demand trends
🐌 Slow-Moving Products

Products with relatively low sales velocity and significant inventory coverage.

Example:

Home Scent Collection

1.0 units/day
38.8 days of inventory

Recommendation:
Consider a limited-time discount,
bundle or cross-sell offer instead of replenishing.
Merchant Action Center

One of the main design goals was to avoid overwhelming merchants with raw analytics.

Instead of displaying dozens of metrics and expecting the merchant to interpret them, the Copilot prioritizes actions.

Example:

ACTION CENTER

1. Plan restock for Oud Royal Eau de Parfum
   WARNING
   5.8 days of inventory remain.

2. Demand spike: Musk Al Tahara
   WARNING
   Demand is elevated and stock coverage is limited.

3. Demand spike: Royal Oud Collection
   WARNING
   High demand requires availability protection.

4. Promote Home Scent Collection
   WARNING
   Slow sales with significant inventory coverage.

5. Protect best seller: Rose Oud
   INFO
   Maintain availability and feature in campaigns.

The idea is:

Prioritize decisions, not data volume.

Merchant Scenarios

The backend contains deterministic demo scenarios so the decision engine can be demonstrated under different merchant conditions.

Available scenarios include:

Scenario	Purpose
Healthy Store	Demonstrates normal inventory conditions
Mixed Store	Demonstrates multiple simultaneous merchant issues
Critical Stock	Tests low inventory detection
Slow Moving Stock	Tests slow-selling products
Overstock	Tests excess inventory
Best Sellers	Tests strong demand
Demand Spike	Tests sudden demand increases
Demand Decline	Tests weakening demand
Stockout	Tests zero-inventory situations
Promotion Opportunity	Tests products suitable for promotional action

This allows the system to demonstrate how the Copilot behaves across different merchant situations without modifying the merchant's actual Salla store data.

Salla Integration

The application includes an OAuth-based Salla integration.

The flow is:

Merchant
   │
   ▼
Connect Salla Store
   │
   ▼
Salla OAuth
   │
   ▼
Merchant Authorization
   │
   ▼
OAuth Callback
   │
   ▼
Access / Refresh Tokens
   │
   ▼
Salla API
   │
   ├── Products
   ├── Orders
   └── Inventory

The application requests the required Salla permissions through the configured OAuth scopes.

Credentials and tokens are intentionally kept outside the Git repository.

Real Data vs Demo Data

A key design decision in this project is keeping the distinction between real store integration and demonstration data explicit.

Real Salla integration

The application is connected to Salla through OAuth and can use merchant store information available through the configured integration.

This includes the integration layer for:

merchant authorization
products
orders
inventory
access tokens
refresh tokens
Demo / synthetic intelligence data

For demonstrating forecasting and decision scenarios without requiring a merchant to have months of historical transactions, the project supplements available transaction history with generated demo data.

This makes it possible to demonstrate situations such as:

demand spikes
demand decline
stockouts
slow-moving products
overstock
best sellers
promotion opportunities

The synthetic layer is clearly treated as demonstration data rather than being presented as actual merchant history.

Architecture
Backend

The backend is built with FastAPI and organized into separate layers.

backend/
│
├── app/
│   ├── main.py
│   │
│   ├── routes/
│   │   ├── dashboard.py
│   │   └── salla_auth.py
│   │
│   ├── services/
│   │   ├── action_center.py
│   │   ├── analysis_context.py
│   │   ├── decision_engine.py
│   │   ├── demand_dataset.py
│   │   ├── demand_features.py
│   │   ├── demand_forecaster.py
│   │   ├── demo_scenarios.py
│   │   ├── forecast_evaluator.py
│   │   ├── merchant_demo_data.py
│   │   ├── merchant_features.py
│   │   ├── merchant_forecast_pipeline.py
│   │   ├── model_selector.py
│   │   ├── recommendation_engine.py
│   │   ├── reorder_engine.py
│   │   ├── salla_api.py
│   │   ├── salla_data_adapter.py
│   │   ├── salla_inventory.py
│   │   ├── salla_merchant_pipeline.py
│   │   ├── salla_ml_adapter.py
│   │   ├── salla_oauth.py
│   │   ├── salla_orders.py
│   │   ├── stockout_engine.py
│   │   ├── stockout_forecaster.py
│   │   ├── stockout_pipeline.py
│   │   ├── synthetic_demand.py
│   │   └── synthetic_orders.py
│   │
│   └── data/
│       └── generate_dataset.py
│
└── datasets/
    ├── products.csv
    ├── orders.csv
    ├── order_items.csv
    ├── inventory_history.csv
    ├── customers.csv
    └── reviews.csv
Intelligence Pipeline

The decision pipeline can be represented as:

Store Data
    │
    ▼
Data Adapter
    │
    ▼
Demand Features
    │
    ├── Average daily demand
    ├── Demand variability
    ├── Active sales days
    └── Total units sold
    │
    ▼
Forecasting
    │
    ├── Daily demand
    └── 7-day demand
    │
    ▼
Inventory Analysis
    │
    ├── Current inventory
    ├── Days of inventory
    └── Stockout risk
    │
    ▼
Decision Engine
    │
    ├── Reorder
    ├── Promote
    ├── Clearance
    ├── Keep stocked
    └── Monitor
    │
    ▼
Action Center
Frontend

The frontend is built using:

Next.js
React
TypeScript
CSS

The dashboard is designed around a merchant-first workflow rather than exposing the underlying machine-learning implementation.

The main interface includes:

Merchant Command Center

A high-level view of:

today's priority
stockout risk
reorder requirements
product count
daily demand
inventory risk
store revenue
Inventory Outlook

Shows products with the shortest inventory runway.

Action Center

Ranks recommended actions by urgency.

Demand Intelligence

Shows the products currently generating the highest estimated demand.

Product-Level Intelligence

Allows merchants to inspect:

demand
stock
inventory runway
status
Store Activity

Displays recent transaction activity available to the intelligence layer.

Example Dashboard

The dashboard is designed to answer the merchant's first question:

"What needs my attention today?"

Example:

MERCHANT COMMAND CENTER

Today's priority

5 warning signals deserve attention.

--------------------------------------------

STOCKOUT RISK
0 products

REORDER NEED
0 units / 7 days

PRODUCTS
20

DAILY DEMAND
129.1 units/day

--------------------------------------------

ACTION CENTER

⚠ Plan restock for Oud Royal Eau de Parfum

⚠ Demand spike: Musk Al Tahara

⚠ Demand spike: Royal Oud Collection

⚠ Demand spike: Amber Nights

⚠ Promote slow-moving Home Scent Collection

ℹ Protect best seller: Rose Oud

The exact values change depending on the connected store and selected demonstration scenario.

Tech Stack
Frontend
Next.js
React
TypeScript
CSS
Backend
Python
FastAPI
Pandas
Data & Intelligence
Demand feature engineering
Time-series demand analysis
Forecasting pipeline
Inventory runway calculations
Stockout detection
Reorder calculations
Decision rules
Recommendation engine
Synthetic demand generation
Integration
Salla OAuth
Salla API
Access token / refresh token handling
Development
Git
GitHub
Uvicorn
Node.js / npm
Running Locally
1. Clone the repository
git clone https://github.com/amanhasankm/salla-merchant-copilot.git

cd salla-merchant-copilot
2. Backend setup
cd backend

python3 -m venv venv

source venv/bin/activate

pip install -r requirements.txt
3. Configure environment variables

Create:

backend/.env

based on:

backend/.env.example

Example:

SALLA_CLIENT_ID=your_client_id
SALLA_CLIENT_SECRET=your_client_secret
SALLA_REDIRECT_URI=http://localhost:8000/auth/salla/callback
SALLA_SCOPES=settings.read orders.read_write products.read offline_access

Never commit the actual .env file.

4. Start the backend

From backend/:

uvicorn app.main:app --reload --port 8000

Backend:

http://localhost:8000

API documentation:

http://localhost:8000/docs

Health check:

http://localhost:8000/api/health
5. Start the frontend

Open another terminal:

cd frontend

npm install

npm run dev

Frontend:

http://localhost:3000
OAuth Development

For local Salla OAuth development, the backend can be exposed through a tunnel such as ngrok.

Example:

ngrok http 8000

The resulting HTTPS URL should be configured as the OAuth redirect endpoint according to the Salla application's configuration.

Do not commit temporary tunnel URLs to the repository.

Security

Sensitive credentials are intentionally excluded from version control.

The repository ignores:

.env
*.db
salla_oauth_states.json
venv/
node_modules/
.next/

Only the example environment configuration is committed.

For production deployment, token storage and secret management should be moved to an appropriate production-grade secrets and database infrastructure.

Current Scope

This project is currently a prototype / proof of concept.

The primary objective is to demonstrate the architecture and product concept rather than provide a production-ready merchant SaaS platform.

Current capabilities include:

Salla OAuth integration
Store data integration
Product analysis
Order analysis
Inventory analysis
Demand analysis
Forecasting pipeline
Stockout detection
Reorder recommendations
Merchant scenarios
Action prioritization
Merchant dashboard
What I Would Build Next

If taking this concept further, I would focus on:

1. Production-grade forecasting

Evaluate multiple forecasting models automatically based on merchant/product characteristics.

2. Merchant-specific seasonality

Account for:

Ramadan
Eid
weekends
campaigns
holidays
historical seasonal patterns
3. Promotion intelligence

Estimate the potential impact of:

discounts
bundles
cross-selling
campaign placement

rather than simply recommending a promotion.

4. Financial intelligence

Extend the decision engine to consider:

revenue
margin
inventory carrying cost
discount impact
customer acquisition cost
5. Explainable recommendations

Every recommendation should answer:

What happened?
        ↓
Why does it matter?
        ↓
What should the merchant do?
        ↓
Why this action?
        ↓
What could happen if they don't act?
6. Continuous learning

Use merchant feedback and historical outcomes to evaluate whether recommendations actually improved:

sell-through
stock availability
revenue
inventory efficiency
Design Philosophy

The central product principle behind this project is:

Merchant software should reduce decision-making effort, not increase it.

A dashboard can tell a merchant:

Inventory = 95 units

But a decision system should tell them:

Inventory = 95 units

Expected demand = 16.3 units/day

Estimated runway = 5.8 days

Risk = Increasing

Recommended action =
Plan replenishment of approximately 343 units.

That difference is what I wanted to explore with this project.

Project Status
🟢 Working
Salla OAuth flow
Backend API
Frontend dashboard
Product data pipeline
Order data pipeline
Inventory pipeline
Demand analysis
Scenario engine
Decision engine
Action Center
Demo environment
🟡 Prototype
Forecasting accuracy
Long-term production infrastructure
Automated model evaluation at merchant scale
Promotion impact prediction
Financial optimization
🔵 Future
Production deployment
Multi-merchant architecture
Advanced ML forecasting
Merchant feedback loops
Recommendation outcome tracking
About

I built Salla Merchant Copilot as an independent project to explore the intersection of:

E-commerce × AI × Data × Merchant Experience

I was particularly interested in understanding how the data generated by an e-commerce platform can be transformed into decisions that are directly useful to merchants.

The project is intentionally built around the Salla ecosystem because I wanted to learn more about the platform and think deeply about the kinds of merchant problems that can be solved on top of it.

I would be very interested in continuing this work in a real product environment and learning from the engineering and product teams building Salla.

Contact

Aman Hasan

GitHub:
https://github.com/amanhasankm

Project:
https://github.com/amanhasankm/salla-merchant-copilot

Final Note

This project is an independent prototype and is not an official Salla product.

Salla names, APIs and platform references are used to describe the integration and the ecosystem this project was built to explore.

The purpose of this project is to demonstrate technical curiosity, product thinking, and an interest in building useful tools for e-commerce merchants.
