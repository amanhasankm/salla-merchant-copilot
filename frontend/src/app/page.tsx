"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

const API_URL =
  process.env.NEXT_PUBLIC_API_URL ||
  "http://127.0.0.1:8000";

/* ============================================================
   TYPES
============================================================ */

type Product = {
  product_id: number;
  name: string;
  category: string;
  price: number;
  sku: string;
  status: string;
  is_available: boolean;

  average_daily_demand?: number | null;
  demand_std?: number | null;
  total_units_sold?: number | null;
  active_sales_days?: number | null;

  current_inventory?: number | null;
  days_of_inventory?: number | null;

  forecast_daily_demand?: number | null;
  forecast_7_day_demand?: number | null;
  demand_trend_pct?: number | null;

  inventory_status?: string;
  demand_status?: string;
  scenario?: string;
  action_type?: string;

  recommended_discount?: number | null;
  recommended_quantity?: number | null;
};

type Action = {
  priority: "critical" | "warning" | "info";
  type: string;
  title: string;
  reason: string;
  recommendation: string;
  product_id: number;

  days_remaining?: number | null;
  daily_demand?: number | null;
  current_inventory?: number | null;
};

type Order = {
  order_id: number;
  order_date: string;
  status: string;
  status_name: string;
  total_amount: number;
  source: string;
};

type DashboardData = {
  success: boolean;

  summary?: {
    total_products: number;
    total_orders: number;
    total_revenue: number;
    daily_demand: number;
    low_stock_products: number;
    critical_stock_products: number;
    action_count?: number;
  };

  actions?: Action[];
  products?: Product[];
  top_products?: Product[];
  recent_orders?: Order[];

  data_sources?: {
    products: string;
    real_orders: number;
    synthetic_orders: number;
  };
};

/* ============================================================
   SAFE HELPERS
============================================================ */

/**
 * Converts anything coming from the API into a safe number.
 *
 * undefined -> fallback
 * null      -> fallback
 * NaN       -> fallback
 * "12.5"    -> 12.5
 */
function safeNumber(
  value: unknown,
  fallback = 0
): number {
  const parsed = Number(value);

  return Number.isFinite(parsed)
    ? parsed
    : fallback;
}

function safeOptionalNumber(
  value: unknown
): number | null {
  const parsed = Number(value);

  return Number.isFinite(parsed)
    ? parsed
    : null;
}

function formatNumber(
  value: unknown
) {
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 1,
  }).format(
    safeNumber(value)
  );
}

function formatInteger(
  value: unknown
) {
  return new Intl.NumberFormat("en-US", {
    maximumFractionDigits: 0,
  }).format(
    safeNumber(value)
  );
}

function formatCurrency(
  value: unknown
) {
  return new Intl.NumberFormat("en-SA", {
    maximumFractionDigits: 0,
  }).format(
    safeNumber(value)
  );
}

function formatOneDecimal(
  value: unknown,
  fallback = "—"
) {
  const number = safeOptionalNumber(value);

  if (number === null) {
    return fallback;
  }

  return number.toFixed(1);
}

function formatDate(
  date: string
) {
  const parsed = new Date(date);

  if (
    Number.isNaN(
      parsed.getTime()
    )
  ) {
    return date;
  }

  return parsed.toLocaleDateString(
    "en-GB",
    {
      day: "2-digit",
      month: "short",
    }
  );
}

function productInitial(
  name?: string
) {
  return (
    name
      ?.trim()
      ?.charAt(0)
      ?.toUpperCase() || "P"
  );
}

/* ============================================================
   INVENTORY HELPERS
============================================================ */

function getRunwayClass(
  days: number | null | undefined
) {
  const value =
    safeOptionalNumber(days);

  if (value === null) {
    return "neutral";
  }

  if (value <= 0) {
    return "critical";
  }

  if (value < 1) {
    return "critical";
  }

  if (value < 3) {
    return "warning";
  }

  return "healthy";
}

function getRunwayLabel(
  days: number | null | undefined
) {
  const value =
    safeOptionalNumber(days);

  if (value === null) {
    return "No data";
  }

  if (value <= 0) {
    return "Out of stock";
  }

  if (value < 1) {
    return "Critical";
  }

  if (value < 3) {
    return "Watch";
  }

  return "Healthy";
}

function getStockMessage(
  days: number | null | undefined
) {
  const value =
    safeOptionalNumber(days);

  if (value === null) {
    return "No data";
  }

  if (value <= 0) {
    return "Out of stock";
  }

  if (value < 1) {
    return "Less than 1 day";
  }

  if (value < 7) {
    return `${value.toFixed(1)} days`;
  }

  return `${Math.round(value)} days`;
}

/* ============================================================
   PAGE
============================================================ */

export default function Home() {
  const [
    data,
    setData,
  ] = useState<DashboardData | null>(
    null
  );

  const [
    loading,
    setLoading,
  ] = useState(true);

  const [
    refreshing,
    setRefreshing,
  ] = useState(false);

  const [
    error,
    setError,
  ] = useState("");

  /* ==========================================================
     DATA LOADING
  ========================================================== */

  const loadDashboard =
    useCallback(
      async () => {
        try {
          setError("");

          const response =
            await fetch(
              `${API_URL}/api/dashboard`,
              {
                cache:
                  "no-store",
              }
            );

          if (!response.ok) {
            throw new Error(
              `Dashboard API request failed: ${response.status}`
            );
          }

          const result =
            await response.json();

          setData(result);
        } catch (err) {
          console.error(
            "Dashboard error:",
            err
          );

          setError(
            "Unable to connect to the merchant intelligence service."
          );
        } finally {
          setLoading(false);
          setRefreshing(false);
        }
      },
      []
    );

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  /* ==========================================================
     DERIVED DATA
  ========================================================== */

  const products =
    useMemo(
      () =>
        Array.isArray(
          data?.products
        )
          ? data!.products!
          : [],
      [data?.products]
    );

  const actions =
    useMemo(
      () =>
        Array.isArray(
          data?.actions
        )
          ? data!.actions!
          : [],
      [data?.actions]
    );

  const recentOrders =
    useMemo(
      () =>
        Array.isArray(
          data?.recent_orders
        )
          ? data!.recent_orders!
          : [],
      [data?.recent_orders]
    );

  const summary =
    data?.summary;

  /* ==========================================================
     NORMALIZED PRODUCTS
     
     This is the important fix.
     
     Every product gets a guaranteed numeric
     average_daily_demand value before the UI
     uses it.
  ========================================================== */

  const normalizedProducts =
    useMemo(() => {
      return products.map(
        (product) => ({
          ...product,

          average_daily_demand:
            safeNumber(
              product.average_daily_demand
            ),

          demand_std:
            safeNumber(
              product.demand_std
            ),

          current_inventory:
            safeOptionalNumber(
              product.current_inventory
            ),

          days_of_inventory:
            safeOptionalNumber(
              product.days_of_inventory
            ),

          forecast_daily_demand:
            safeNumber(
              product.forecast_daily_demand ??
                product.average_daily_demand
            ),

          forecast_7_day_demand:
            safeNumber(
              product.forecast_7_day_demand
            ),
        })
      );
    }, [products]);

  /* ==========================================================
     CRITICAL PRODUCTS
  ========================================================== */

  const criticalProducts =
    useMemo(() => {
      return [
        ...normalizedProducts,
      ]
        .filter(
          (product) => {
            const days =
              safeOptionalNumber(
                product.days_of_inventory
              );

            return (
              days !== null &&
              days < 1
            );
          }
        )
        .sort(
          (a, b) =>
            safeNumber(
              a.days_of_inventory,
              999
            ) -
            safeNumber(
              b.days_of_inventory,
              999
            )
        );
    }, [normalizedProducts]);

  /* ==========================================================
     WATCH PRODUCTS
  ========================================================== */

  const watchProducts =
    useMemo(() => {
      return [
        ...normalizedProducts,
      ]
        .filter(
          (product) => {
            const days =
              safeOptionalNumber(
                product.days_of_inventory
              );

            return (
              days !== null &&
              days >= 1 &&
              days < 7
            );
          }
        )
        .sort(
          (a, b) =>
            safeNumber(
              a.days_of_inventory,
              999
            ) -
            safeNumber(
              b.days_of_inventory,
              999
            )
        );
    }, [normalizedProducts]);

  /* ==========================================================
     DEMAND PRODUCTS
  ========================================================== */

  const demandProducts =
    useMemo(() => {
      return [
        ...normalizedProducts,
      ]
        .sort(
          (a, b) =>
            safeNumber(
              b.average_daily_demand
            ) -
            safeNumber(
              a.average_daily_demand
            )
        )
        .slice(0, 6);
    }, [normalizedProducts]);

  /*
   * Guaranteed safe product.
   */
  const strongestProduct =
    demandProducts.length > 0
      ? demandProducts[0]
      : null;

  /* ==========================================================
     ACTIONS
  ========================================================== */

  const criticalActions =
    useMemo(
      () =>
        actions.filter(
          (action) =>
            action.priority ===
            "critical"
        ),
      [actions]
    );

  const warningActions =
    useMemo(
      () =>
        actions.filter(
          (action) =>
            action.priority ===
            "warning"
        ),
      [actions]
    );

  /* ==========================================================
     TOP DEMAND SHARE
  ========================================================== */

  const topDemandShare =
    useMemo(() => {
      const totalDemand =
        safeNumber(
          summary?.daily_demand
        );

      if (
        totalDemand <= 0
      ) {
        return 0;
      }

      const topDemand =
        demandProducts
          .slice(0, 5)
          .reduce(
            (
              total,
              product
            ) =>
              total +
              safeNumber(
                product.average_daily_demand
              ),
            0
          );

      return Math.min(
        100,
        Math.round(
          (topDemand /
            totalDemand) *
            100
        )
      );
    }, [
      summary?.daily_demand,
      demandProducts,
    ]);

  /* ==========================================================
     REORDER UNITS
  ========================================================== */

  const estimatedReorderUnits =
    useMemo(() => {
      if (
        criticalProducts.length ===
        0
      ) {
        return 0;
      }

      return criticalProducts.reduce(
        (
          total,
          product
        ) => {
          const demand =
            safeNumber(
              product.average_daily_demand
            );

          const stock =
            safeNumber(
              product.current_inventory
            );

          const needed =
            Math.max(
              0,
              Math.ceil(
                demand * 7 -
                  stock
              )
            );

          return (
            total + needed
          );
        },
        0
      );
    }, [criticalProducts]);

  /* ==========================================================
     INVENTORY RISK
  ========================================================== */

  const inventoryRiskValue =
    useMemo(() => {
      return criticalProducts.reduce(
        (
          total,
          product
        ) => {
          const demand =
            safeNumber(
              product.average_daily_demand
            );

          const stock =
            safeNumber(
              product.current_inventory
            );

          return (
            total +
            Math.max(
              0,
              demand * 7 -
                stock
            )
          );
        },
        0
      );
    }, [criticalProducts]);

  /* ==========================================================
     MAX DEMAND
  ========================================================== */

  const maxDemand =
    useMemo(() => {
      return Math.max(
        ...demandProducts.map(
          (product) =>
            safeNumber(
              product.average_daily_demand
            )
        ),
        1
      );
    }, [demandProducts]);

  /* ==========================================================
     TODAY'S PRIORITY
  ========================================================== */

  const todayPriority =
    useMemo(() => {
      if (
        criticalProducts.length >
        0
      ) {
        const product =
          criticalProducts[0];

        const days =
          safeNumber(
            product.days_of_inventory
          );

        const demand =
          safeNumber(
            product.average_daily_demand
          );

        const stock =
          safeNumber(
            product.current_inventory
          );

        const quantity =
          Math.max(
            0,
            Math.ceil(
              demand * 7 -
                stock
            )
          );

        return {
          type:
            "replenish",
          product,
          days,
          demand,
          quantity,
        };
      }

      if (
        warningActions.length >
        0
      ) {
        return {
          type:
            "warning",
          product: null,
          days: null,
          demand: null,
          quantity: 0,
        };
      }

      return {
        type:
          "healthy",
        product: null,
        days: null,
        demand: null,
        quantity: 0,
      };
    }, [
      criticalProducts,
      warningActions,
    ]);

  /* ==========================================================
     REFRESH
  ========================================================== */

  const handleRefresh =
    async () => {
      setRefreshing(true);
      await loadDashboard();
    };

  /* ==========================================================
     LOADING
  ========================================================== */

  if (loading) {
    return (
      <main className="dashboard">
        <aside className="sidebar">
          <div className="brand">
            <div className="brand-mark">
              S
            </div>

            <div>
              <div className="brand-name">
                Salla Copilot
              </div>

              <div className="brand-subtitle">
                Merchant Intelligence
              </div>
            </div>
          </div>
        </aside>

        <section className="main-content">
          <div
            className="loading-card"
            style={{
              minHeight:
                "70vh",
              justifyContent:
                "center",
              flexDirection:
                "column",
              textAlign:
                "center",
            }}
          >
            <div className="loader large"></div>

            <div>
              <strong>
                Preparing your
                merchant briefing
              </strong>

              <p>
                Analyzing inventory,
                demand and store
                activity.
              </p>
            </div>
          </div>
        </section>
      </main>
    );
  }

  /* ==========================================================
     MAIN
  ========================================================== */

  return (
    <main className="dashboard">

      {/* ======================================================
          SIDEBAR
      ======================================================= */}

      <aside className="sidebar">

        <div className="brand">
          <div className="brand-mark">
            S
          </div>

          <div>
            <div className="brand-name">
              Salla Copilot
            </div>

            <div className="brand-subtitle">
              Merchant Intelligence
            </div>
          </div>
        </div>

        <nav className="navigation">

          <a
            href="#overview"
            className="nav-item active"
          >
            <span>⌂</span>
            Overview
          </a>

          <a
            href="#actions"
            className="nav-item"
          >
            <span>!</span>
            What to do

            {criticalActions.length >
              0 && (
              <b
                className="nav-count"
                style={{
                  marginLeft:
                    "auto",
                }}
              >
                {
                  criticalActions.length
                }
              </b>
            )}
          </a>

          <a
            href="#inventory"
            className="nav-item"
          >
            <span>▣</span>
            Inventory
          </a>

          <a
            href="#demand"
            className="nav-item"
          >
            <span>↗</span>
            Demand
          </a>

          <a
            href="#orders"
            className="nav-item"
          >
            <span>◷</span>
            Orders
          </a>

        </nav>

        <div className="sidebar-bottom">

          <div className="connection">
            <span className="status-dot"></span>

            <div>
              <strong>
                Salla Connected
              </strong>

              <small>
                Store data available
              </small>
            </div>
          </div>

        </div>

      </aside>

      {/* ======================================================
          MAIN CONTENT
      ======================================================= */}

      <section className="main-content">

        {/* HEADER */}

        <header
          className="topbar"
          id="overview"
        >

          <div>

            <div className="eyebrow">
              MERCHANT COMMAND CENTER
            </div>

            <h1>
              Good afternoon
            </h1>

            <p>
              Here&apos;s what needs
              your attention today.
            </p>

          </div>

          <button
            className="refresh-button"
            onClick={
              handleRefresh
            }
            disabled={
              refreshing
            }
          >
            <span
              className={
                refreshing
                  ? "spin"
                  : ""
              }
            >
              ↻
            </span>{" "}
            {refreshing
              ? "Refreshing..."
              : "Refresh data"}
          </button>

        </header>

        {/* ERROR */}

        {error && (
          <div className="error-card">

            <strong>
              Connection error
            </strong>

            <p>
              {error}
            </p>

            <button
              className="refresh-button"
              onClick={
                handleRefresh
              }
            >
              Try again
            </button>

          </div>
        )}

        {!error && summary && (
          <>

            {/* ==================================================
                1. PRIMARY DECISION
            =================================================== */}

            <section className="priority-panel">

              <div className="priority-panel-left">

                <div className="priority-kicker">
                  PRIORITY FOR TODAY
                </div>

                {todayPriority.type ===
                  "replenish" &&
                todayPriority.product ? (
                  <>

                    <h2>
                      Replenish{" "}
                      <strong>
                        {
                          todayPriority
                            .product
                            .name
                        }
                      </strong>
                    </h2>

                    <p>
                      This product has
                      only{" "}
                      <strong>
                        {formatOneDecimal(
                          todayPriority.days
                        )}{" "}
                        days
                      </strong>{" "}
                      of stock left at
                      its current sales
                      rate.
                    </p>

                    <div className="priority-action">
                      <span>
                        →
                      </span>

                      <strong>
                        Recommended:
                        replenish
                        about{" "}
                        {
                          todayPriority.quantity
                        }{" "}
                        units
                      </strong>
                    </div>

                  </>
                ) : warningActions.length >
                  0 ? (
                  <>

                    <h2>
                      Review{" "}
                      <strong>
                        today&apos;s
                        merchant
                        actions
                      </strong>
                    </h2>

                    <p>
                      There are{" "}
                      <strong>
                        {
                          warningActions.length
                        }{" "}
                        warning
                        signals
                      </strong>{" "}
                      that deserve
                      attention today.
                    </p>

                    <div className="priority-action">
                      <span>
                        →
                      </span>

                      <strong>
                        Start with the
                        highest-priority
                        action below.
                      </strong>
                    </div>

                  </>
                ) : (
                  <>

                    <h2>
                      Inventory is
                      currently stable
                    </h2>

                    <p>
                      No products are
                      projected to stock
                      out in the immediate
                      term.
                    </p>

                    {actions.length >
                      0 && (
                      <div className="priority-action">
                        <span>
                          →
                        </span>

                        <strong>
                          Review today&apos;s
                          recommended
                          promotions and
                          growth actions.
                        </strong>
                      </div>
                    )}

                  </>
                )}

              </div>

              <div className="priority-panel-right">

                <div>

                  <span>
                    STOCKOUT RISK
                  </span>

                  <strong>
                    {safeNumber(
                      summary.critical_stock_products
                    )}
                  </strong>

                  <small>
                    products
                  </small>

                </div>

                <div>

                  <span>
                    REORDER NEED
                  </span>

                  <strong>
                    {formatNumber(
                      estimatedReorderUnits
                    )}
                  </strong>

                  <small>
                    units / 7 days
                  </small>

                </div>

              </div>

            </section>

            {/* ==================================================
                2. KPI STRIP
            =================================================== */}

            <section className="stats-grid">

              <div className="stat-card">

                <div className="stat-label">
                  PRODUCTS
                </div>

                <div className="stat-value">
                  {formatInteger(
                    summary.total_products
                  )}
                </div>

                <div className="stat-description">
                  Active catalog
                </div>

              </div>

              <div className="stat-card">

                <div className="stat-label">
                  DAILY DEMAND
                </div>

                <div className="stat-value">
                  {formatNumber(
                    summary.daily_demand
                  )}
                </div>

                <div className="stat-description">
                  Units expected per day
                </div>

              </div>

              <div className="stat-card danger">

                <div className="stat-label">
                  AT RISK
                </div>

                <div className="stat-value">
                  {formatInteger(
                    summary.critical_stock_products
                  )}
                </div>

                <div className="stat-description">
                  Less than 1 day of
                  stock
                </div>

              </div>

              <div className="stat-card">

                <div className="stat-label">
                  STORE REVENUE
                </div>

                <div
                  className="stat-value"
                  style={{
                    fontSize:
                      "24px",
                  }}
                >
                  {formatCurrency(
                    summary.total_revenue
                  )}{" "}
                  SAR
                </div>

                <div className="stat-description">
                  {formatNumber(
                    summary.total_orders
                  )}{" "}
                  orders analyzed
                </div>

              </div>

            </section>

            {/* ==================================================
                3. INVENTORY OUTLOOK
            =================================================== */}

            <section
              className="content-section"
              id="inventory"
            >

              <div className="section-header">

                <div>

                  <div className="section-eyebrow">
                    INVENTORY OUTLOOK
                  </div>

                  <h2>
                    Where your stock is
                    under pressure
                  </h2>

                  <p>
                    Products with the
                    shortest inventory
                    runway are shown first.
                  </p>

                </div>

                <span className="live-badge">
                  ● LIVE INVENTORY
                </span>

              </div>

              <div
                className="inventory-overview-grid"
                style={{
                  display:
                    "grid",
                  gridTemplateColumns:
                    "minmax(0, 1.7fr) minmax(280px, 1fr)",
                  gap: "16px",
                }}
              >

                {/* RUNWAY */}

                <div className="table-card">

                  <div
                    style={{
                      padding:
                        "18px 20px",
                      borderBottom:
                        "1px solid var(--border)",
                    }}
                  >

                    <strong>
                      Stock runway
                    </strong>

                    <p
                      style={{
                        margin:
                          "5px 0 0",
                        fontSize:
                          "11px",
                        color:
                          "var(--muted)",
                      }}
                    >
                      How long current
                      inventory is expected
                      to last.
                    </p>

                  </div>

                  <div
                    style={{
                      padding:
                        "8px 20px 12px",
                    }}
                  >

                    {[
                      ...criticalProducts,
                      ...watchProducts,
                    ]
                      .slice(0, 7)
                      .map(
                        (
                          product
                        ) => {

                          const demand =
                            safeNumber(
                              product.average_daily_demand
                            );

                          const stock =
                            safeNumber(
                              product.current_inventory
                            );

                          const days =
                            safeOptionalNumber(
                              product.days_of_inventory
                            );

                          const barWidth =
                            Math.min(
                              100,
                              Math.max(
                                3,
                                (safeNumber(
                                  days
                                ) /
                                  7) *
                                  100
                              )
                            );

                          return (
                            <div
                              key={
                                product.product_id
                              }
                              style={{
                                display:
                                  "grid",
                                gridTemplateColumns:
                                  "155px 1fr 75px",
                                gap:
                                  "14px",
                                alignItems:
                                  "center",
                                padding:
                                  "13px 0",
                                borderBottom:
                                  "1px solid #f0f1f3",
                              }}
                            >

                              <div>

                                <strong
                                  style={{
                                    display:
                                      "block",
                                    fontSize:
                                      "12px",
                                  }}
                                >
                                  {
                                    product.name
                                  }
                                </strong>

                                <span
                                  style={{
                                    display:
                                      "block",
                                    fontSize:
                                      "9px",
                                    color:
                                      "var(--muted)",
                                    marginTop:
                                      "3px",
                                  }}
                                >
                                  {
                                    formatNumber(
                                      stock
                                    )
                                  }{" "}
                                  units ·{" "}
                                  {demand.toFixed(
                                    1
                                  )}
                                  /day
                                </span>

                              </div>

                              <div>

                                <div
                                  style={{
                                    height:
                                      "7px",
                                    background:
                                      "#eef0f2",
                                    borderRadius:
                                      "10px",
                                    overflow:
                                      "hidden",
                                  }}
                                >

                                  <div
                                    style={{
                                      width: `${barWidth}%`,
                                      height:
                                        "100%",
                                      background:
                                        days !==
                                          null &&
                                        days <
                                          1
                                          ? "#c73d3d"
                                          : "#b76a00",
                                      borderRadius:
                                        "10px",
                                    }}
                                  />

                                </div>

                                <span
                                  style={{
                                    display:
                                      "block",
                                    marginTop:
                                      "5px",
                                    fontSize:
                                      "9px",
                                    color:
                                      "var(--muted)",
                                  }}
                                >
                                  0 days
                                  {"          "}
                                  7 days
                                </span>

                              </div>

                              <span
                                className={`runway ${getRunwayClass(
                                  days
                                )}`}
                                style={{
                                  textAlign:
                                    "center",
                                }}
                              >
                                {getStockMessage(
                                  days
                                )}
                              </span>

                            </div>
                          );
                        }
                      )}

                    {criticalProducts.length ===
                      0 &&
                      watchProducts.length ===
                        0 && (
                        <div
                          style={{
                            padding:
                              "45px 20px",
                            textAlign:
                              "center",
                          }}
                        >

                          <strong>
                            Inventory looks
                            healthy
                          </strong>

                          <p
                            style={{
                              color:
                                "var(--muted)",
                              fontSize:
                                "11px",
                            }}
                          >
                            No products are
                            currently in the
                            immediate
                            stock-risk zone.
                          </p>

                        </div>
                      )}

                  </div>

                </div>

                {/* RISK SUMMARY */}

                <div className="table-card">

                  <div
                    style={{
                      padding:
                        "20px",
                    }}
                  >

                    <div className="section-eyebrow">
                      INVENTORY DECISION
                    </div>

                    <h3
                      style={{
                        margin:
                          "7px 0",
                        fontSize:
                          "17px",
                      }}
                    >
                      {criticalProducts.length >
                      0
                        ? "Protect your fastest movers"
                        : "Inventory is in good shape"}
                    </h3>

                    <p
                      style={{
                        color:
                          "var(--muted)",
                        fontSize:
                          "11px",
                        lineHeight:
                          1.7,
                        marginBottom:
                          "20px",
                      }}
                    >
                      {criticalProducts.length >
                      0
                        ? `${criticalProducts.length} products have less than one day of projected stock. Replenishing the highest-demand items first gives you the biggest protection against stockouts.`
                        : "Current demand does not indicate an immediate stockout risk."}
                    </p>

                    <div
                      style={{
                        display:
                          "grid",
                        gridTemplateColumns:
                          "1fr 1fr",
                        gap: "10px",
                      }}
                    >

                      <div
                        style={{
                          padding:
                            "14px",
                          background:
                            "#fff5f5",
                          border:
                            "1px solid #f0d2d2",
                          borderRadius:
                            "10px",
                        }}
                      >

                        <span
                          style={{
                            display:
                              "block",
                            fontSize:
                              "9px",
                            color:
                              "var(--muted)",
                            letterSpacing:
                              ".08em",
                          }}
                        >
                          CRITICAL
                        </span>

                        <strong
                          style={{
                            display:
                              "block",
                            marginTop:
                              "5px",
                            fontSize:
                              "22px",
                          }}
                        >
                          {formatInteger(
                            summary.critical_stock_products
                          )}
                        </strong>

                      </div>

                      <div
                        style={{
                          padding:
                            "14px",
                          background:
                            "#fff8ed",
                          border:
                            "1px solid #f1dfc2",
                          borderRadius:
                            "10px",
                        }}
                      >

                        <span
                          style={{
                            display:
                              "block",
                            fontSize:
                              "9px",
                            color:
                              "var(--muted)",
                            letterSpacing:
                              ".08em",
                          }}
                        >
                          WATCH
                        </span>

                        <strong
                          style={{
                            display:
                              "block",
                            marginTop:
                              "5px",
                            fontSize:
                              "22px",
                          }}
                        >
                          {
                            watchProducts.length
                          }
                        </strong>

                      </div>

                    </div>

                    <div
                      style={{
                        marginTop:
                          "12px",
                        padding:
                          "14px",
                        background:
                          "#f8f9fa",
                        borderRadius:
                          "10px",
                      }}
                    >

                      <span
                        style={{
                          display:
                            "block",
                          fontSize:
                            "9px",
                          color:
                            "var(--muted)",
                          letterSpacing:
                            ".08em",
                        }}
                      >
                        ESTIMATED REORDER NEED
                      </span>

                      <strong
                        style={{
                          display:
                            "block",
                          fontSize:
                            "20px",
                          marginTop:
                            "5px",
                        }}
                      >
                        {formatNumber(
                          estimatedReorderUnits
                        )}{" "}
                        units
                      </strong>

                      <small
                        style={{
                          color:
                            "var(--muted)",
                          fontSize:
                            "9px",
                        }}
                      >
                        Approximate 7-day
                        demand coverage
                      </small>

                    </div>

                  </div>

                </div>

              </div>

            </section>

            {/* ==================================================
                4. ACTION CENTER
            =================================================== */}

            <section
              className="content-section"
              id="actions"
            >

              <div className="section-header">

                <div>

                  <div className="section-eyebrow">
                    ACTION CENTER
                  </div>

                  <h2>
                    What you should do
                  </h2>

                  <p>
                    Actions are ranked by
                    urgency, not by raw data
                    volume.
                  </p>

                </div>

                <div
                  style={{
                    display:
                      "flex",
                    gap: "7px",
                  }}
                >

                  <span className="critical-pill">
                    {
                      criticalActions.length
                    }{" "}
                    critical
                  </span>

                  <span className="warning-pill">
                    {
                      warningActions.length
                    }{" "}
                    warnings
                  </span>

                </div>

              </div>

              <div className="action-list">

                {actions.length ===
                0 ? (
                  <div className="empty-card">

                    <div className="empty-icon">
                      ✓
                    </div>

                    <h3>
                      Nothing needs
                      immediate action
                    </h3>

                    <p>
                      Your current demand
                      and inventory signals
                      are within healthy
                      levels.
                    </p>

                  </div>
                ) : (
                  actions
                    .slice(0, 8)
                    .map(
                      (
                        action,
                        index
                      ) => {

                        const days =
                          safeOptionalNumber(
                            action.days_remaining
                          );

                        const demand =
                          safeOptionalNumber(
                            action.daily_demand
                          );

                        return (
                          <article
                            className={`action-row ${action.priority}`}
                            key={`${action.product_id}-${index}`}
                          >

                            <div className="action-priority">
                              <span>
                                {action.priority ===
                                "critical"
                                  ? "!"
                                  : "•"}
                              </span>
                            </div>

                            <div className="action-main">

                              <div className="action-title-row">

                                <h3>
                                  {
                                    action.title
                                  }
                                </h3>

                                <span
                                  className={`priority-badge ${action.priority}`}
                                >
                                  {
                                    action.priority
                                  }
                                </span>

                              </div>

                              <p>
                                {
                                  action.reason
                                }
                              </p>

                              <div className="action-recommendation">

                                <span>
                                  DO THIS
                                </span>

                                <strong>
                                  {
                                    action.recommendation
                                  }
                                </strong>

                              </div>

                            </div>

                            <div className="action-metrics">

                              <div>

                                <strong>
                                  {days !==
                                  null
                                    ? days.toFixed(
                                        1
                                      )
                                    : "—"}
                                </strong>

                                <span>
                                  days left
                                </span>

                              </div>

                              <div>

                                <strong>
                                  {demand !==
                                  null
                                    ? demand.toFixed(
                                        1
                                      )
                                    : "—"}
                                </strong>

                                <span>
                                  units/day
                                </span>

                              </div>

                            </div>

                            <button className="review-button">
                              Review
                            </button>

                          </article>
                        );
                      }
                    )
                )}

              </div>

            </section>

            {/* ==================================================
                5. DEMAND
            =================================================== */}

            <section
              className="content-section"
              id="demand"
            >

              <div className="section-header">

                <div>

                  <div className="section-eyebrow">
                    DEMAND INTELLIGENCE
                  </div>

                  <h2>
                    What is selling fastest?
                  </h2>

                  <p>
                    Prioritize inventory
                    based on estimated daily
                    demand.
                  </p>

                </div>

              </div>

              <div
                className="demand-panel"
                style={{
                  background:
                    "var(--surface)",
                  border:
                    "1px solid var(--border)",
                  borderRadius:
                    "12px",
                  padding:
                    "22px",
                }}
              >

                <div
                  style={{
                    display:
                      "grid",
                    gridTemplateColumns:
                      "minmax(0, 1fr) 260px",
                    gap: "28px",
                  }}
                >

                  {/* BAR CHART */}

                  <div>

                    {demandProducts.map(
                      (
                        product,
                        index
                      ) => {

                        const demand =
                          safeNumber(
                            product.average_daily_demand
                          );

                        const width =
                          Math.min(
                            100,
                            Math.max(
                              0,
                              (demand /
                                maxDemand) *
                                100
                            )
                          );

                        return (
                          <div
                            key={
                              product.product_id
                            }
                            style={{
                              display:
                                "grid",
                              gridTemplateColumns:
                                "145px 1fr 70px",
                              alignItems:
                                "center",
                              gap: "12px",
                              marginBottom:
                                "16px",
                            }}
                          >

                            <div
                              style={{
                                display:
                                  "flex",
                                alignItems:
                                  "center",
                                gap: "8px",
                              }}
                            >

                              <span
                                style={{
                                  width:
                                    "23px",
                                  height:
                                    "23px",
                                  borderRadius:
                                    "6px",
                                  background:
                                    "#f1f2f4",
                                  display:
                                    "flex",
                                  alignItems:
                                    "center",
                                  justifyContent:
                                    "center",
                                  fontSize:
                                    "9px",
                                  fontWeight:
                                    700,
                                }}
                              >
                                {
                                  index +
                                  1
                                }
                              </span>

                              <strong
                                style={{
                                  fontSize:
                                    "11px",
                                  whiteSpace:
                                    "nowrap",
                                  overflow:
                                    "hidden",
                                  textOverflow:
                                    "ellipsis",
                                }}
                              >
                                {
                                  product.name
                                }
                              </strong>

                            </div>

                            <div
                              style={{
                                height:
                                  "10px",
                                background:
                                  "#eef0f2",
                                borderRadius:
                                  "20px",
                                overflow:
                                  "hidden",
                              }}
                            >

                              <div
                                style={{
                                  width: `${width}%`,
                                  height:
                                    "100%",
                                  background:
                                    index ===
                                    0
                                      ? "#111318"
                                      : "#9ca1aa",
                                  borderRadius:
                                    "20px",
                                }}
                              />

                            </div>

                            <strong
                              style={{
                                textAlign:
                                  "right",
                                fontSize:
                                  "11px",
                              }}
                            >
                              {demand.toFixed(
                                1
                              )}
                              /day
                            </strong>

                          </div>
                        );
                      }
                    )}

                    {demandProducts.length ===
                      0 && (
                      <div
                        style={{
                          padding:
                            "40px",
                          textAlign:
                            "center",
                          color:
                            "var(--muted)",
                        }}
                      >
                        No demand data
                        available.
                      </div>
                    )}

                  </div>

                  {/* DEMAND INTERPRETATION */}

                  <div
                    style={{
                      borderLeft:
                        "1px solid var(--border)",
                      paddingLeft:
                        "25px",
                    }}
                  >

                    <div className="section-eyebrow">
                      COPILOT READ
                    </div>

                    <h3
                      style={{
                        margin:
                          "7px 0 8px",
                        fontSize:
                          "17px",
                      }}
                    >
                      {strongestProduct
                        ? strongestProduct.name
                        : "Top product"}{" "}
                      leads demand
                    </h3>

                    <p
                      style={{
                        color:
                          "var(--muted)",
                        fontSize:
                          "11px",
                        lineHeight:
                          1.7,
                      }}
                    >
                      The top five products
                      represent approximately{" "}
                      <strong>
                        {
                          topDemandShare
                        }
                        %
                      </strong>{" "}
                      of estimated daily
                      demand.
                    </p>

                    <div
                      style={{
                        marginTop:
                          "18px",
                        padding:
                          "13px",
                        background:
                          "#f8f9fa",
                        borderRadius:
                          "9px",
                      }}
                    >

                      <span
                        style={{
                          display:
                            "block",
                          color:
                            "var(--muted)",
                          fontSize:
                            "9px",
                        }}
                      >
                        TOP PRODUCT
                      </span>

                      <strong
                        style={{
                          display:
                            "block",
                          marginTop:
                            "4px",
                          fontSize:
                            "15px",
                        }}
                      >
                        {strongestProduct
                          ?.name ||
                          "—"}
                      </strong>

                      <span
                        style={{
                          color:
                            "var(--muted)",
                          fontSize:
                            "10px",
                        }}
                      >
                        {strongestProduct
                          ? `${formatOneDecimal(
                              strongestProduct.average_daily_demand,
                              "0.0"
                            )} units/day`
                          : "No data"}
                      </span>

                    </div>

                    <div
                      style={{
                        marginTop:
                          "9px",
                        padding:
                          "13px",
                        background:
                          "#f8f9fa",
                        borderRadius:
                          "9px",
                      }}
                    >

                      <span
                        style={{
                          display:
                            "block",
                          color:
                            "var(--muted)",
                          fontSize:
                            "9px",
                        }}
                      >
                        7-DAY DEMAND
                      </span>

                      <strong
                        style={{
                          display:
                            "block",
                          marginTop:
                            "4px",
                          fontSize:
                            "15px",
                        }}
                      >
                        {formatNumber(
                          safeNumber(
                            summary.daily_demand
                          ) * 7
                        )}{" "}
                        units
                      </strong>

                    </div>

                  </div>

                </div>

              </div>

            </section>

            {/* ==================================================
                6. INVENTORY TABLE
            =================================================== */}

            <section className="content-section">

              <div className="section-header">

                <div>

                  <div className="section-eyebrow">
                    PRODUCT LEVEL
                  </div>

                  <h2>
                    Inventory detail
                  </h2>

                  <p>
                    Use this view when you
                    need to investigate a
                    specific product.
                  </p>

                </div>

              </div>

              <div className="table-card">

                <table>

                  <thead>
                    <tr>

                      <th>
                        PRODUCT
                      </th>

                      <th>
                        DEMAND
                      </th>

                      <th>
                        STOCK
                      </th>

                      <th>
                        RUNWAY
                      </th>

                      <th>
                        STATUS
                      </th>

                    </tr>
                  </thead>

                  <tbody>

                    {[
                      ...normalizedProducts,
                    ]
                      .sort(
                        (a, b) =>
                          safeNumber(
                            a.days_of_inventory,
                            999
                          ) -
                          safeNumber(
                            b.days_of_inventory,
                            999
                          )
                      )
                      .slice(0, 10)
                      .map(
                        (
                          product
                        ) => {

                          const demand =
                            safeNumber(
                              product.average_daily_demand
                            );

                          const stock =
                            safeOptionalNumber(
                              product.current_inventory
                            );

                          const days =
                            safeOptionalNumber(
                              product.days_of_inventory
                            );

                          return (
                            <tr
                              key={
                                product.product_id
                              }
                            >

                              <td>

                                <div className="product-cell">

                                  <div className="product-number">
                                    {
                                      productInitial(
                                        product.name
                                      )
                                    }
                                  </div>

                                  <div>

                                    <strong>
                                      {
                                        product.name
                                      }
                                    </strong>

                                    <small>
                                      SKU{" "}
                                      {
                                        product.sku ||
                                        "—"
                                      }
                                    </small>

                                  </div>

                                </div>

                              </td>

                              <td>

                                <strong>
                                  {demand.toFixed(
                                    1
                                  )}
                                </strong>

                                <span className="table-muted">
                                  {" "}
                                  units/day
                                </span>

                              </td>

                              <td>

                                <strong>
                                  {stock !==
                                  null
                                    ? formatNumber(
                                        stock
                                      )
                                    : "—"}
                                </strong>

                                <span className="table-muted">
                                  {" "}
                                  units
                                </span>

                              </td>

                              <td>

                                <strong>
                                  {days !==
                                  null
                                    ? `${days.toFixed(
                                        1
                                      )} days`
                                    : "—"}
                                </strong>

                              </td>

                              <td>

                                <span
                                  className={`runway ${getRunwayClass(
                                    days
                                  )}`}
                                >
                                  {
                                    getRunwayLabel(
                                      days
                                    )
                                  }
                                </span>

                              </td>

                            </tr>
                          );
                        }
                      )}

                  </tbody>

                </table>

              </div>

            </section>

            {/* ==================================================
                7. RECENT ORDERS
            =================================================== */}

            <section
              className="content-section"
              id="orders"
            >

              <div className="section-header">

                <div>

                  <div className="section-eyebrow">
                    STORE ACTIVITY
                  </div>

                  <h2>
                    Recent orders
                  </h2>

                  <p>
                    Latest transactions
                    available to the
                    intelligence layer.
                  </p>

                </div>

              </div>

              <div className="table-card">

                <table>

                  <thead>
                    <tr>

                      <th>
                        ORDER
                      </th>

                      <th>
                        DATE
                      </th>

                      <th>
                        STATUS
                      </th>

                      <th>
                        VALUE
                      </th>

                      <th>
                        SOURCE
                      </th>

                    </tr>
                  </thead>

                  <tbody>

                    {recentOrders
                      .slice(0, 6)
                      .map(
                        (
                          order
                        ) => (
                          <tr
                            key={
                              order.order_id
                            }
                          >

                            <td>
                              <strong>
                                #
                                {
                                  order.order_id
                                }
                              </strong>
                            </td>

                            <td>
                              {formatDate(
                                order.order_date
                              )}
                            </td>

                            <td>
                              <span className="order-status">
                                {
                                  order.status_name ||
                                  order.status ||
                                  "Unknown"
                                }
                              </span>
                            </td>

                            <td>

                              <strong>
                                {formatCurrency(
                                  order.total_amount
                                )}{" "}
                                SAR
                              </strong>

                            </td>

                            <td>

                              <span
                                className={
                                  order.source ===
                                  "salla"
                                    ? "source-live"
                                    : "source-demo"
                                }
                              >
                                {order.source ===
                                "salla"
                                  ? "Salla"
                                  : "Demo"}
                              </span>

                            </td>

                          </tr>
                        )
                      )}

                    {recentOrders.length ===
                      0 && (
                      <tr>
                        <td
                          colSpan={5}
                          style={{
                            textAlign:
                              "center",
                            padding:
                              "35px",
                            color:
                              "var(--muted)",
                          }}
                        >
                          No recent orders
                          available.
                        </td>
                      </tr>
                    )}

                  </tbody>

                </table>

              </div>

            </section>

            {/* ==================================================
                8. COPILOT SUMMARY
            =================================================== */}

            <section className="copilot-summary">

              <div>

                <div className="section-eyebrow">
                  COPILOT SUMMARY
                </div>

                <h2>
                  {criticalProducts.length >
                  0
                    ? "Your immediate priority is inventory availability."
                    : actions.length >
                      0
                    ? "Your immediate priority is today's merchant actions."
                    : "Your store is operating within healthy ranges."}
                </h2>

                <p>
                  {criticalProducts.length >
                  0
                    ? `There are ${criticalProducts.length} products with less than one day of projected stock. ${
                        strongestProduct?.name ||
                        "Your fastest-moving product"
                      } is currently generating the strongest demand, so inventory decisions should prioritize high-demand products first.`
                    : actions.length >
                      0
                    ? "Inventory is not showing an immediate stockout emergency. Focus on the recommended actions below to improve sell-through, protect strong sellers and respond to changing demand."
                    : "Current inventory coverage is healthy. Continue monitoring demand and stock levels as sales change."}
                </p>

              </div>

              <div className="copilot-summary-metrics">

                <div>

                  <span>
                    STOCK AT RISK
                  </span>

                  <strong>
                    {formatNumber(
                      inventoryRiskValue
                    )}
                  </strong>

                  <small>
                    units needed for
                    approximate 7-day
                    coverage
                  </small>

                </div>

                <div>

                  <span>
                    DEMAND CONCENTRATION
                  </span>

                  <strong>
                    {
                      topDemandShare
                    }
                    %
                  </strong>

                  <small>
                    from the top 5
                    products
                  </small>

                </div>

              </div>

            </section>

            {/* ==================================================
                DEMO INFORMATION
            =================================================== */}

            <section className="demo-notice">

              <div className="demo-notice-icon">
                i
              </div>

              <div>

                <strong>
                  Demo environment
                </strong>

                <p>
                  Product and inventory
                  signals are connected to
                  Salla. Historical
                  transaction volume is
                  currently supplemented
                  with generated demo
                  transactions so the
                  decision engine can
                  demonstrate how the
                  product would work with a
                  merchant&apos;s history.
                </p>

                <div className="demo-stats">

                  <span>
                    <strong>
                      {formatInteger(
                        data?.data_sources
                          ?.real_orders ??
                          0
                      )}
                    </strong>{" "}
                    real Salla orders
                  </span>

                  <span>
                    <strong>
                      {formatNumber(
                        data?.data_sources
                          ?.synthetic_orders ??
                          0
                      )}
                    </strong>{" "}
                    generated history
                  </span>

                </div>

              </div>

            </section>

            <footer className="footer">

              <span>
                Salla Copilot · Merchant
                Intelligence
              </span>

              <span>
                Built around actionable
                merchant signals
              </span>

            </footer>

          </>
        )}

      </section>

      {/* ======================================================
          LOCAL PAGE STYLES
      ======================================================= */}

      <style jsx global>{`

        .priority-panel {
          background: #15171c;
          color: white;
          border-radius: 14px;
          padding: 26px 28px;
          margin-bottom: 18px;
          display: grid;
          grid-template-columns: 1fr 320px;
          gap: 30px;
          align-items: stretch;
        }

        .priority-panel-left {
          padding-right: 20px;
          border-right: 1px solid #2b2e35;
        }

        .priority-kicker {
          font-size: 10px;
          font-weight: 800;
          letter-spacing: 0.14em;
          color: #8e929c;
        }

        .priority-panel h2 {
          font-size: 23px;
          letter-spacing: -0.035em;
          margin: 10px 0 7px;
        }

        .priority-panel p {
          margin: 0;
          color: #a8acb4;
          font-size: 12px;
          line-height: 1.6;
          max-width: 650px;
        }

        .priority-action {
          margin-top: 17px;
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 11px;
        }

        .priority-action span {
          color: #fff;
        }

        .priority-panel-right {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 10px;
        }

        .priority-panel-right > div {
          background: #202329;
          border: 1px solid #2d3037;
          border-radius: 10px;
          padding: 16px;
          display: flex;
          flex-direction: column;
          justify-content: center;
        }

        .priority-panel-right span {
          color: #858a94;
          font-size: 9px;
          font-weight: 800;
          letter-spacing: 0.1em;
        }

        .priority-panel-right strong {
          font-size: 25px;
          margin-top: 7px;
        }

        .priority-panel-right small {
          color: #858a94;
          font-size: 9px;
          margin-top: 2px;
        }

        .stats-grid {
          margin-bottom: 38px;
        }

        .stats-grid .stat-card {
          min-height: 125px;
        }

        .content-section {
          margin-bottom: 48px;
        }

        .content-section + .content-section {
          border-top: 1px solid transparent;
        }

        .section-header {
          margin-bottom: 17px;
        }

        .section-header h2 {
          font-size: 21px;
        }

        .section-header p {
          color: var(--muted);
          font-size: 11px;
          margin: 6px 0 0;
        }

        .action-list {
          display: flex;
          flex-direction: column;
          gap: 8px;
        }

        .action-row {
          display: grid;
          grid-template-columns: 38px minmax(0, 1fr) 155px 82px;
          align-items: center;
          gap: 16px;
          background: white;
          border: 1px solid var(--border);
          border-radius: 11px;
          padding: 16px 18px;
        }

        .action-row.critical {
          border-left: 3px solid #c73d3d;
        }

        .action-row.warning {
          border-left: 3px solid #b76a00;
        }

        .action-priority {
          width: 30px;
          height: 30px;
          border-radius: 8px;
          background: #fff0f0;
          color: #c73d3d;
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 800;
        }

        .action-row.warning .action-priority {
          background: #fff5e5;
          color: #b76a00;
        }

        .action-title-row {
          display: flex;
          align-items: center;
          gap: 8px;
        }

        .action-main h3 {
          margin: 0;
          font-size: 13px;
        }

        .action-main > p {
          margin: 5px 0 9px;
          color: var(--muted);
          font-size: 10px;
          line-height: 1.5;
        }

        .priority-badge {
          font-size: 8px;
          text-transform: uppercase;
          letter-spacing: 0.08em;
          font-weight: 800;
          padding: 4px 7px;
          border-radius: 20px;
        }

        .priority-badge.critical {
          color: #c73d3d;
          background: #fff0f0;
        }

        .priority-badge.warning {
          color: #b76a00;
          background: #fff5e5;
        }

        .priority-badge.info {
          color: #666;
          background: #f1f2f4;
        }

        .action-recommendation {
          display: flex;
          gap: 7px;
          align-items: baseline;
          font-size: 10px;
        }

        .action-recommendation span {
          color: var(--muted);
          font-size: 8px;
          font-weight: 800;
          letter-spacing: 0.08em;
        }

        .action-recommendation strong {
          font-size: 10px;
        }

        .action-metrics {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 12px;
        }

        .action-metrics div {
          padding-left: 12px;
          border-left: 1px solid var(--border);
        }

        .action-metrics strong {
          display: block;
          font-size: 15px;
        }

        .action-metrics span {
          display: block;
          margin-top: 3px;
          color: var(--muted);
          font-size: 8px;
        }

        .review-button {
          border: 1px solid var(--border);
          background: white;
          border-radius: 7px;
          padding: 8px 10px;
          font-size: 10px;
          font-weight: 700;
          cursor: pointer;
        }

        .review-button:hover {
          background: #f5f6f7;
        }

        .copilot-summary {
          background: #15171c;
          color: white;
          border-radius: 14px;
          padding: 25px;
          display: grid;
          grid-template-columns: 1fr 330px;
          gap: 30px;
          margin-bottom: 30px;
        }

        .copilot-summary .section-eyebrow {
          color: #858a94;
        }

        .copilot-summary h2 {
          margin: 8px 0;
          font-size: 18px;
          letter-spacing: -0.025em;
        }

        .copilot-summary p {
          color: #a8acb4;
          font-size: 11px;
          line-height: 1.7;
          max-width: 720px;
          margin: 0;
        }

        .copilot-summary-metrics {
          display: grid;
          grid-template-columns: 1fr 1fr;
          gap: 10px;
        }

        .copilot-summary-metrics > div {
          background: #202329;
          border: 1px solid #2b2e35;
          border-radius: 9px;
          padding: 15px;
        }

        .copilot-summary-metrics span {
          display: block;
          color: #858a94;
          font-size: 8px;
          letter-spacing: 0.08em;
          font-weight: 800;
        }

        .copilot-summary-metrics strong {
          display: block;
          font-size: 23px;
          margin-top: 6px;
        }

        .copilot-summary-metrics small {
          display: block;
          color: #858a94;
          font-size: 8px;
          margin-top: 3px;
          line-height: 1.4;
        }

        .demo-notice {
          background: #fafafa;
          border: 1px solid var(--border);
          border-radius: 11px;
          padding: 18px 20px;
          display: flex;
          gap: 13px;
          margin-top: 25px;
        }

        .demo-notice-icon {
          width: 24px;
          height: 24px;
          border-radius: 50%;
          background: #eef0f2;
          display: flex;
          align-items: center;
          justify-content: center;
          font-size: 10px;
          font-weight: 800;
          flex-shrink: 0;
        }

        .demo-notice strong {
          font-size: 11px;
        }

        .demo-notice p {
          color: var(--muted);
          font-size: 10px;
          line-height: 1.6;
          margin: 5px 0 10px;
        }

        .demo-stats {
          display: flex;
          gap: 18px;
          color: var(--muted);
          font-size: 9px;
        }

        .demo-stats strong {
          color: var(--text);
          font-size: 10px;
        }

        .nav-count {
          min-width: 18px;
          height: 18px;
          padding: 0 5px;
          border-radius: 20px;
          background: #c73d3d;
          color: white;
          display: inline-flex;
          align-items: center;
          justify-content: center;
          font-size: 8px;
        }

        .spin {
          display: inline-block;
          animation: spin 0.8s linear infinite;
        }

        .loader.large {
          width: 30px;
          height: 30px;
        }

        @keyframes spin {
          from {
            transform: rotate(0deg);
          }

          to {
            transform: rotate(360deg);
          }
        }

        @media (max-width: 1100px) {

          .priority-panel {
            grid-template-columns: 1fr;
          }

          .priority-panel-left {
            border-right: 0;
            border-bottom: 1px solid #2b2e35;
            padding-right: 0;
            padding-bottom: 20px;
          }

          .inventory-overview-grid {
            grid-template-columns: 1fr !important;
          }

          .demand-panel > div {
            grid-template-columns: 1fr !important;
          }

          .demand-panel > div > div:last-child {
            border-left: 0 !important;
            border-top: 1px solid var(--border);
            padding-left: 0 !important;
            padding-top: 20px;
          }

          .copilot-summary {
            grid-template-columns: 1fr;
          }

        }

        @media (max-width: 800px) {

          .action-row {
            grid-template-columns: 32px 1fr;
          }

          .action-metrics {
            grid-column: 2;
          }

          .review-button {
            grid-column: 2;
            width: max-content;
          }

          .priority-panel-right {
            grid-template-columns: 1fr 1fr;
          }

        }

        @media (max-width: 600px) {

          .priority-panel-right {
            grid-template-columns: 1fr;
          }

          .demand-panel {
            padding: 15px !important;
          }

          .demand-panel > div > div:first-child > div {
            grid-template-columns: 100px 1fr 55px !important;
          }

          .copilot-summary-metrics {
            grid-template-columns: 1fr;
          }

          .demo-stats {
            flex-direction: column;
            gap: 5px;
          }

        }

      `}</style>

    </main>
  );
}