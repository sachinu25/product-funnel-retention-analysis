-- 08_category_funnel.sql
-- Product-category funnel: which categories get viewed a lot but rarely added to cart or bought?
-- Uses the nested hits.product array (double UNNEST).

WITH product_events AS (
  SELECT
    CONCAT(s.fullVisitorId, '-', CAST(s.visitId AS STRING))  AS session_id,
    h.eCommerceAction.action_type                           AS action,
    p.v2ProductCategory                                     AS category,
    IFNULL(p.productRevenue, 0)                             AS product_revenue
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` AS s,
       UNNEST(s.hits) AS h,
       UNNEST(h.product) AS p
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
    AND h.eCommerceAction.action_type IN ('2', '3', '6')
    AND IFNULL(p.isImpression, FALSE) = FALSE
),

by_category AS (
  SELECT
    category,
    COUNT(DISTINCT IF(action = '2', session_id, NULL))      AS view_sessions,
    COUNT(DISTINCT IF(action = '3', session_id, NULL))      AS cart_sessions,
    COUNT(DISTINCT IF(action = '6', session_id, NULL))      AS purchase_sessions,
    ROUND(SUM(IF(action = '6', product_revenue, 0)) / 1e6, 2) AS revenue_usd
  FROM product_events
  WHERE category IS NOT NULL
    AND category NOT IN ('(not set)', '${productitem.product.origCatName}')
  GROUP BY category
)

SELECT
  category,
  view_sessions,
  cart_sessions,
  purchase_sessions,
  revenue_usd,
  ROUND(SAFE_DIVIDE(cart_sessions, view_sessions), 4)       AS view_to_cart_rate,
  ROUND(SAFE_DIVIDE(purchase_sessions, cart_sessions), 4)   AS cart_to_purchase_rate
FROM by_category
WHERE view_sessions >= 1000
ORDER BY view_sessions DESC
LIMIT 15;
