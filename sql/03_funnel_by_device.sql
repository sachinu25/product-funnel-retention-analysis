-- 03_funnel_by_device.sql
-- Same strict funnel as 02, split by device (desktop / mobile / tablet),
-- plus raw purchase conversion (any purchase in the session) for the significance test.

WITH session_flags AS (
  SELECT
    CONCAT(s.fullVisitorId, '-', CAST(s.visitId AS STRING))                AS session_id,
    ANY_VALUE(s.device.deviceCategory)                                    AS device,
    MAX(IF(h.eCommerceAction.action_type = '2', 1, 0))                    AS viewed_product,
    MAX(IF(h.eCommerceAction.action_type = '3', 1, 0))                    AS added_to_cart,
    MAX(IF(h.eCommerceAction.action_type = '5', 1, 0))                    AS started_checkout,
    MAX(IF(h.eCommerceAction.action_type = '6'
           OR IFNULL(s.totals.transactions, 0) > 0, 1, 0))                AS purchased
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*` AS s
  LEFT JOIN UNNEST(s.hits) AS h
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
  GROUP BY session_id
)

SELECT
  device,
  COUNT(*)                                                                AS sessions,
  SUM(viewed_product)                                                     AS product_views,
  SUM(viewed_product * added_to_cart)                                     AS add_to_cart,
  SUM(viewed_product * added_to_cart * started_checkout)                  AS checkouts,
  SUM(viewed_product * added_to_cart * started_checkout * purchased)      AS purchases,
  SUM(purchased)                                                          AS any_purchase_sessions
FROM session_flags
GROUP BY device
ORDER BY sessions DESC;
