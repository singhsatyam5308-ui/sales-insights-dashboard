"""All analysis SQL (SQLite). :country is 'All' or one country name."""
WHERE = "(:country = 'All' OR country = :country)"

KPIS = f"""
SELECT SUM(amount) AS revenue,
       COUNT(DISTINCT CASE WHEN cancelled = 0 THEN invoiceno END) AS orders,
       COUNT(DISTINCT customerid) AS customers,
       -100.0 * SUM(CASE WHEN cancelled = 1 THEN amount ELSE 0 END)
              / SUM(CASE WHEN cancelled = 0 THEN amount END) AS cancelled_pct
FROM sales WHERE {WHERE}
"""

# CTE + LAG (month-on-month growth) + running total
MONTHLY = f"""
WITH m AS (
    SELECT month, SUM(amount) AS revenue FROM sales
    WHERE {WHERE} GROUP BY month
)
SELECT month,
       ROUND(revenue) AS revenue,
       ROUND(100.0 * (revenue / LAG(revenue) OVER (ORDER BY month) - 1), 1) AS growth_pct,
       ROUND(SUM(revenue) OVER (ORDER BY month)) AS running_total
FROM m ORDER BY month
"""

# CTE + RANK + share of total
TOP_PRODUCTS = f"""
WITH p AS (
    SELECT stockcode, MAX(description) AS product, SUM(amount) AS revenue
    FROM sales WHERE {WHERE} GROUP BY stockcode
)
SELECT RANK() OVER (ORDER BY revenue DESC) AS rank,
       product,
       ROUND(revenue) AS revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2) AS share_pct
FROM p ORDER BY revenue DESC LIMIT 10
"""

# Chained CTEs + NTILE: customers split into five equal groups by spend
CUSTOMER_GROUPS = f"""
WITH c AS (
    SELECT customerid, SUM(amount) AS revenue FROM sales
    WHERE customerid IS NOT NULL AND {WHERE}
    GROUP BY customerid HAVING SUM(amount) > 0
),
g AS (
    SELECT revenue, NTILE(5) OVER (ORDER BY revenue DESC) AS grp FROM c
)
SELECT grp AS customer_group,
       COUNT(*) AS customers,
       ROUND(SUM(revenue)) AS revenue,
       ROUND(100.0 * SUM(revenue) / SUM(SUM(revenue)) OVER (), 1) AS share_pct
FROM g GROUP BY grp ORDER BY grp
"""

# Customers with more than one order
REPEAT = f"""
WITH c AS (
    SELECT customerid,
           COUNT(DISTINCT CASE WHEN cancelled = 0 THEN invoiceno END) AS orders,
           SUM(amount) AS revenue
    FROM sales WHERE customerid IS NOT NULL AND {WHERE}
    GROUP BY customerid
)
SELECT 100.0 * AVG(orders > 1) AS customers_pct,
       100.0 * SUM(CASE WHEN orders > 1 THEN revenue ELSE 0 END) / SUM(revenue) AS revenue_pct
FROM c WHERE orders > 0
"""

COUNTRIES = """
WITH c AS (SELECT country, SUM(amount) AS revenue FROM sales GROUP BY country)
SELECT country,
       ROUND(revenue) AS revenue,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 1) AS share_pct
FROM c ORDER BY revenue DESC LIMIT 5
"""
