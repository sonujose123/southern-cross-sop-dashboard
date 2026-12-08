-- Southern Cross Beverages Pty Ltd — analytical database schema (SQLite)
-- Star-friendly design: product dimension + weekly fact tables.
-- All data is simulated/synthetic. Dates stored ISO (YYYY-MM-DD); the
-- dashboard formats them as DD/MM/YYYY for Australian display.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS products (
    product_id          TEXT PRIMARY KEY,
    product_name        TEXT NOT NULL,
    product_category    TEXT NOT NULL,
    package_size_litres REAL NOT NULL,
    units_per_case      INTEGER NOT NULL,
    production_line     TEXT NOT NULL,
    unit_cost           REAL NOT NULL,
    selling_price       REAL NOT NULL,
    shelf_life_days     INTEGER NOT NULL,
    active_status       TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS calendar (
    calendar_date       TEXT PRIMARY KEY,
    week_number         INTEGER NOT NULL,
    month               INTEGER NOT NULL,
    quarter             INTEGER NOT NULL,
    financial_year      TEXT NOT NULL,
    season              TEXT NOT NULL,
    public_holiday_flag INTEGER NOT NULL DEFAULT 0,
    promotion_flag      INTEGER NOT NULL DEFAULT 0,
    week_start          TEXT NOT NULL,
    week_end            TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS sales (
    sales_date            TEXT NOT NULL,
    product_id            TEXT NOT NULL REFERENCES products(product_id),
    region                TEXT NOT NULL,
    sales_quantity_cases  REAL NOT NULL,
    sales_revenue         REAL NOT NULL,
    promotion_flag        INTEGER NOT NULL DEFAULT 0,
    discount_percentage   REAL NOT NULL DEFAULT 0,
    customer_segment      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS production (
    production_date   TEXT NOT NULL,
    production_line   TEXT NOT NULL,
    product_id        TEXT NOT NULL REFERENCES products(product_id),
    planned_quantity  REAL NOT NULL,
    actual_quantity   REAL NOT NULL,
    good_quantity     REAL NOT NULL,
    rejected_quantity REAL NOT NULL,
    production_hours  REAL NOT NULL,
    downtime_hours    REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS capacity (
    production_line           TEXT NOT NULL,
    production_date           TEXT NOT NULL,
    available_hours           REAL NOT NULL,
    planned_maintenance_hours REAL NOT NULL,
    ideal_production_rate     REAL NOT NULL,
    maximum_capacity_cases    REAL NOT NULL,
    PRIMARY KEY (production_line, production_date)
);

CREATE TABLE IF NOT EXISTS inventory (
    snapshot_date        TEXT NOT NULL,
    product_id           TEXT NOT NULL REFERENCES products(product_id),
    warehouse_region     TEXT NOT NULL,
    opening_stock_cases  REAL NOT NULL,
    received_quantity    REAL NOT NULL,
    dispatched_quantity  REAL NOT NULL,
    closing_stock_cases  REAL NOT NULL,
    safety_stock         REAL NOT NULL,
    reorder_level        REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS packaging (
    packaging_material_id   TEXT PRIMARY KEY,
    packaging_material_name TEXT NOT NULL,
    product_id              TEXT NOT NULL REFERENCES products(product_id),
    consumption_per_case    REAL NOT NULL,
    available_quantity      REAL NOT NULL,
    reorder_level           REAL NOT NULL,
    supplier_lead_time_days INTEGER NOT NULL,
    unit_cost               REAL NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_sales_product_date ON sales(product_id, sales_date);
CREATE INDEX IF NOT EXISTS idx_sales_region       ON sales(region);
CREATE INDEX IF NOT EXISTS idx_production_line    ON production(production_line, production_date);
CREATE INDEX IF NOT EXISTS idx_inventory_product  ON inventory(product_id, snapshot_date);
