# Salla Merchant Copilot

### AI-Powered Merchant Intelligence & Decision Support for Salla Stores

Salla Merchant Copilot is an independent project I built to explore how AI, demand forecasting, inventory intelligence, and merchant analytics could be combined into a practical decision-support system for Salla merchants.

Instead of only showing merchants what happened in their store, the system is designed around a more useful question:

> **"What should the merchant do next?"**

The platform connects to Salla through OAuth, retrieves merchant/product information, analyzes sales and inventory signals, generates demand intelligence, identifies operational risks, and converts those signals into prioritized merchant actions.

---

## Why I Built This

I built this project because I am interested in Salla's ecosystem and in the engineering problems involved in helping merchants make better decisions from their store data.

The goal was not to build another analytics dashboard.

I wanted to explore a merchant copilot that could move from:

**Data → Analysis → Prediction → Decision → Action**

This project is an independent technical exploration and is not an official Salla product.

---

# What It Does

The Merchant Copilot analyzes a merchant's store and identifies situations such as:

### Inventory Intelligence

- Stockout risk
- Critical inventory
- Low inventory
- Reorder opportunities
- Healthy inventory
- Overstock
- Slow-moving inventory

### Demand Intelligence

- Strong sellers
- Best sellers
- Demand spikes
- Demand decline
- Slow-moving products
- Demand concentration
- Daily demand estimation
- Short-term demand forecasting

### Merchant Opportunities

- Promotion opportunities
- Clearance opportunities
- Replenishment recommendations
- Bundle opportunities
- Cross-sell opportunities
- Protect-best-seller recommendations

### Action Center

Instead of presenting a large amount of raw information, the system prioritizes actions according to urgency.

For example:

> **Plan restock for Oud Royal Eau de Parfum**

> Approximately 5.8 days of inventory remain.

> **Recommended action:** Plan replenishment before inventory becomes critical.

The idea is to make merchant intelligence operational rather than purely descriptive.

---

# Core Workflow

```text
                 SALLA STORE
                     │
                     ▼
              OAuth Connection
                     │
                     ▼
             Salla Store Data
                     │
          ┌──────────┼──────────┐
          ▼          ▼          ▼
       Products    Orders    Inventory
          │          │          │
          └──────────┼──────────┘
                     ▼
             Data Processing
                     │
                     ▼
             Demand Features
                     │
                     ▼
            Forecasting Layer
                     │
                     ▼
           Inventory Intelligence
                     │
                     ▼
             Decision Engine
                     │
                     ▼
          Recommendation Engine
                     │
                     ▼
              ACTION CENTER
                     │
                     ▼
             Merchant Decision

             Main Features
1. Salla OAuth Integration

The backend implements an OAuth-based connection flow for connecting a Salla merchant store.

The integration handles:

OAuth authorization
OAuth state generation
Callback validation
Authorization-code exchange
Access-token storage
Refresh-token handling
Authenticated Salla API requests

Credentials are loaded through environment variables rather than being stored in source code.

2. Merchant Dashboard

The frontend provides a merchant command center focused on actionable information.

The dashboard includes:

Merchant health overview
Inventory runway
Stockout risk
Reorder requirements
Daily demand
Revenue
Product-level intelligence
Recent merchant activity
Prioritized actions
Demand concentration
Copilot summaries
3. Demand Intelligence

The system transforms transaction history into product-level demand signals.

For each product it can calculate signals such as:

Average daily demand
Demand variability
Active sales days
Total units sold
Demand rank
Demand share
Forecast daily demand
Forecast 7-day demand

These signals are then used by the downstream decision engines.

4. Inventory Intelligence

Inventory is evaluated against expected demand.

A simplified concept is:

Days of Inventory
=
Current Inventory
/
Expected Daily Demand

This allows the system to identify products that may require:

Immediate replenishment
Monitoring
Continued stocking
Promotion
Clearance
Demo Scenarios

The project contains deterministic demo scenarios so the decision engine can be demonstrated even when a connected merchant does not naturally have every possible condition.

Available scenarios include:

Healthy Store
Mixed Store
Critical Stock
Slow Moving Stock
Overstock
Best Sellers
Demand Spike
Demand Decline
Stockout
Promotion Opportunity

This makes it possible to demonstrate the system across different merchant situations rather than only showing a healthy store.

Example Merchant Scenarios
Critical Stock
High demand
      +
Low inventory
      ↓
Critical stock signal
      ↓
Replenishment recommendation
Demand Spike
Historical demand
      ↓
Demand increases sharply
      ↓
Forecast increases
      ↓
Inventory runway decreases
      ↓
Merchant warning
Slow Moving Product
Low demand
      +
Large inventory
      ↓
Slow-moving signal
      ↓
Promotion / bundle / clearance recommendation
Best Seller
High demand
      +
Strong sales velocity
      ↓
Best-seller signal
      ↓
Protect availability
      ↓
Keep stocked / campaign opportunity
Stockout
Inventory = 0
      +
Expected demand > 0
      ↓
Stockout signal
      ↓
High-priority merchant action
Decision Intelligence

One of the main design goals of the project is to avoid simply displaying metrics.

For example:

Raw Analytics
Product: Royal Oud Collection
Demand: 17.9 units/day
Inventory: 197 units
Merchant Intelligence
Royal Oud Collection is one of the strongest
demand products in the catalog.

Protect availability and monitor replenishment
because demand concentration is high.

The system therefore attempts to translate metrics into decisions.

Technical Architecture
Backend

Built with:

Python
FastAPI
Pandas
Requests
SQLite
OAuth 2.0

Backend responsibilities include:

API
│
├── Salla OAuth
├── Salla API communication
├── Data adapters
├── Merchant data processing
├── Demand analysis
├── Forecasting
├── Inventory intelligence
├── Stockout analysis
├── Reorder engine
├── Recommendation engine
├── Decision engine
└── Action center
Frontend

Built with:

Next.js
React
TypeScript
CSS

The frontend is designed as a merchant command center rather than a generic analytics dashboard.

It emphasizes:

Clear hierarchy
Risk visibility
Action prioritization
Product-level investigation
Decision-oriented summaries
Machine Learning / Intelligence Layer

The project contains separate components for:

Demand feature generation
Demand forecasting
Forecast evaluation
Model selection
Stockout forecasting
Reorder calculations
Merchant recommendations

The architecture intentionally separates these responsibilities so that forecasting and decision logic can evolve independently.

Data Strategy

The project supports a combination of:

Real Salla data

When a merchant store is connected, product and store information can be retrieved from Salla.

Generated historical data

For demonstration purposes, historical transaction volume can be supplemented with generated transactions.

This allows the system to demonstrate:

Long-term demand patterns
Inventory scenarios
Forecasting
Merchant recommendations

without requiring a merchant to already have every possible historical condition.

Generated data is clearly treated as demo data rather than pretending it is real merchant activity.

Project Structure
salla-merchant-copilot/
│
├── backend/
│   │
│   ├── app/
│   │   ├── data/
│   │   │
│   │   ├── routes/
│   │   │   ├── dashboard.py
│   │   │   └── salla_auth.py
│   │   │
│   │   └── services/
│   │       ├── action_center.py
│   │       ├── analysis_context.py
│   │       ├── decision_engine.py
│   │       ├── demand_dataset.py
│   │       ├── demand_features.py
│   │       ├── demand_forecaster.py
│   │       ├── demo_scenarios.py
│   │       ├── forecast_evaluator.py
│   │       ├── merchant_demo_data.py
│   │       ├── merchant_features.py
│   │       ├── merchant_forecast_pipeline.py
│   │       ├── model_selector.py
│   │       ├── recommendation_engine.py
│   │       ├── reorder_engine.py
│   │       ├── salla_api.py
│   │       ├── salla_data_adapter.py
│   │       ├── salla_inventory.py
│   │       ├── salla_merchant_pipeline.py
│   │       ├── salla_ml_adapter.py
│   │       ├── salla_oauth.py
│   │       ├── salla_orders.py
│   │       ├── stockout_engine.py
│   │       ├── stockout_forecaster.py
│   │       └── stockout_pipeline.py
│   │
│   └── datasets/
│
├── frontend/
│   │
│   └── src/
│       └── app/
│           ├── page.tsx
│           └── globals.css
│
├── .gitignore
└── README.md
Running Locally
Backend

Create and activate a virtual environment:

cd backend

python3 -m venv venv
source venv/bin/activate

Install dependencies:

pip install -r requirements.txt

Create your local environment file:

cp .env.example .env

Add your Salla application credentials to .env.

Then start the API:

uvicorn app.main:app --reload --port 8000

The backend will be available at:

http://localhost:8000

API documentation:

http://localhost:8000/docs
Frontend

Open another terminal:

cd frontend
npm install
npm run dev

The frontend will normally be available at:

http://localhost:3000
Environment Variables

The project intentionally does not commit credentials.

Create:

backend/.env

using:

backend/.env.example

Example:

SALLA_CLIENT_ID=
SALLA_CLIENT_SECRET=
SALLA_REDIRECT_URI=
SALLA_SCOPES=settings.read orders.read_write products.read offline_access

Never commit real credentials, access tokens, refresh tokens, or token databases.

Demo Philosophy

The demo is intentionally designed to answer three questions:

1. What is happening?

Example:

Inventory runway: 5.8 days
2. Why does it matter?
Demand is strong and available inventory
may not provide sufficient coverage.
3. What should the merchant do?
Plan replenishment before inventory becomes critical.

This is the central idea behind the Merchant Copilot.

Current Limitations

This is an independent prototype rather than a production Salla application.

Some areas that would require further work before production deployment include:

Production-grade persistent infrastructure
Comprehensive authentication and authorization
Background job infrastructure
Advanced forecast validation
More extensive historical data
Production observability
Automated testing at scale
Rate-limit handling
Robust multi-merchant isolation
Production deployment architecture
More sophisticated recommendation evaluation

The project is intended primarily as a technical exploration and demonstration.

Future Direction

Potential areas I would explore further include:

Merchant-level anomaly detection
More advanced demand forecasting
Promotion effectiveness prediction
Customer segmentation
Product affinity / bundle recommendations
Revenue forecasting
Margin-aware recommendations
Supplier lead-time intelligence
Automated replenishment planning
Natural-language merchant queries
Conversational merchant copilot
Experimentation and recommendation feedback loops

A particularly interesting direction would be moving from:

"Here is a recommendation."

towards:

"Here is the recommendation,
here is why the model made it,
here is the expected impact,
and here is what happened after the merchant acted."
Motivation

I built this project independently as a way to learn more deeply about the problems faced by e-commerce merchants and the engineering challenges involved in building intelligent tools around a commerce platform.

I am particularly interested in opportunities where:

software engineering + data + AI + merchant experience

come together to solve practical problems.

Salla is an ecosystem I am genuinely interested in, which is why I chose to build this project around Salla rather than creating a generic e-commerce demo.

I would be excited to discuss the project, receive feedback from the Salla team, and explore opportunities where I could contribute.

Disclaimer

This project is an independent, unofficial prototype.

It is not affiliated with, endorsed by, or an official product of Salla.

Salla trademarks and APIs belong to their respective owners.

Author

Aman Hasan

Independent developer and engineering student interested in:

Software Engineering
AI / ML
Data-driven products
E-commerce technology
Decision-support systems