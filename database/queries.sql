-- Southern Cross Beverages — example analytical queries (SQLite).
-- Mirrors the SQL used by the dashboard executive KPIs.

-- 1. Total historical sales volume and revenue
SELECT ROUND(SUM(sales_quantity_cases), 0) AS total_cases,
       ROUND(SUM(sales_revenue), 2)        AS revenue_aud
FROM sales;

-- 2. Weekly national demand (cases) — demand trend series
SELECT sales_date,
       ROUND(SUM(sales_quantity_cases), 0) AS demand_cases,
       ROUND(SUM(sales_revenue), 0)        AS revenue_aud
FROM sales
GROUP BY sales_date
ORDER BY sales_date;

-- 3. Demand by product category
SELECT p.product_category,
       ROUND(SUM(s.sales_quantity_cases), 0) AS cases,
       ROUND(SUM(s.sales_revenue), 0)        AS revenue_aud
FROM sales s JOIN products p USING (product_id)
GROUP BY p.product_category
ORDER BY cases DESC;

-- 4. Demand by region
SELECT region,
       ROUND(SUM(sales_quantity_cases), 0) AS cases,
       ROUND(SUM(sales_revenue), 0)        AS revenue_aud
FROM sales
GROUP BY region
ORDER BY cases DESC;

-- 5. Production vs maximum capacity by line/week (utilisation)
SELECT pr.production_date, pr.production_line,
       ROUND(SUM(pr.actual_quantity), 0)              AS actual_cases,
       ROUND(MAX(c.maximum_capacity_cases), 0)        AS max_capacity_cases,
       ROUND(SUM(pr.actual_quantity) * 100.0
             / MAX(c.maximum_capacity_cases), 1)      AS utilisation_pct
FROM production pr
JOIN capacity c
  ON c.production_line = pr.production_line
 AND c.production_date = pr.production_date
GROUP BY pr.production_date, pr.production_line
ORDER BY pr.production_date, pr.production_line;

-- 6. Latest inventory value by product (closing stock x unit cost)
SELECT i.product_id, p.product_name, p.product_category,
       ROUND(i.closing_stock_cases, 0)          AS closing_cases,
       ROUND(i.closing_stock_cases * p.unit_cost, 0) AS inventory_value_aud
FROM inventory i JOIN products p USING (product_id)
WHERE i.snapshot_date = (SELECT MAX(snapshot_date) FROM inventory)
ORDER BY inventory_value_aud DESC;
