-- 08_category_funnel.sql
-- Product-category engagement: which categories get viewed a lot but rarely added to cart?
-- Uses the nested hits.product array (double UNNEST).
-- Note: in this GA export, purchase hits do not carry a product category, so the
-- category funnel stops at add-to-cart (purchases are analysed at session level in 02/03).

WITH product_events AS (
  SELECT
    CONCAT(s.fullVisitorId, '-', CAST(s.visitId AS STRING))  AS session_id,
    h.eCommerceAction.action_type                           AS action,
    p.v2ProductCategory                                     AS category
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` AS s,
       UNNEST(s.hits) AS h,
       UNNEST(h.product) AS p
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
    AND h.eCommerceAction.action_type IN ('2', '3')
    AND IFNULL(p.isImpression, FALSE) = FALSE
),

by_category AS (
  SELECT
    category,
    COUNT(DISTINCT IF(action = '2', session_id, NULL))      AS view_sessions,
    COUNT(DISTINCT IF(action = '3', session_id, NULL))      AS cart_sessions
  FROM product_events
  WHERE category IS NOT NULL
    AND category != '(not set)'
    AND NOT STARTS_WITH(category, '$')                      -- unrendered template placeholders
  GROUP BY category
)

SELECT
  category,
  view_sessions,
  cart_sessions,
  ROUND(SAFE_DIVIDE(cart_sessions, view_sessions), 4)       AS view_to_cart_rate
FROM by_category
WHERE view_sessions >= 1000
ORDER BY view_sessions DESC
LIMIT 15;
