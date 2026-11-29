-- 10_weekly_kpis.sql
-- Weekly KPI trend with 4-week rolling metrics (window functions), the kind of
-- table that sits behind a product health dashboard.

WITH weekly AS (
  SELECT
    DATE_TRUNC(PARSE_DATE('%Y%m%d', date), WEEK(MONDAY))            AS week,
    COUNT(*)                                                        AS sessions,
    COUNT(DISTINCT fullVisitorId)                                   AS users,
    COUNTIF(IFNULL(totals.transactions, 0) > 0)                     AS converting_sessions,
    ROUND(SUM(IFNULL(totals.totalTransactionRevenue, 0)) / 1e6, 2)  AS revenue_usd
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
  GROUP BY week
)

SELECT
  week,
  sessions,
  users,
  converting_sessions,
  revenue_usd,
  ROUND(SAFE_DIVIDE(converting_sessions, sessions), 4)              AS conversion_rate,
  ROUND(AVG(sessions) OVER w4, 1)                                   AS sessions_4w_avg,
  ROUND(SAFE_DIVIDE(SUM(converting_sessions) OVER w4, SUM(sessions) OVER w4), 4) AS conversion_rate_4w,
  ROUND(SUM(revenue_usd) OVER w4, 2)                                AS revenue_4w
FROM weekly
WINDOW w4 AS (ORDER BY week ROWS BETWEEN 3 PRECEDING AND CURRENT ROW)
ORDER BY week;
