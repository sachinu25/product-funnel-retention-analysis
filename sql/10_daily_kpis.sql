-- 10_daily_kpis.sql
-- Daily KPI trend with 7-day rolling averages (window functions), the kind of
-- table that sits behind a product health dashboard.

WITH daily AS (
  SELECT
    PARSE_DATE('%Y%m%d', date)                                      AS day,
    COUNT(*)                                                        AS sessions,
    COUNT(DISTINCT fullVisitorId)                                   AS users,
    COUNTIF(IFNULL(totals.transactions, 0) > 0)                     AS converting_sessions,
    ROUND(SUM(IFNULL(totals.totalTransactionRevenue, 0)) / 1e6, 2)  AS revenue_usd
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
  GROUP BY day
)

SELECT
  day,
  sessions,
  users,
  converting_sessions,
  revenue_usd,
  ROUND(SAFE_DIVIDE(converting_sessions, sessions), 4)              AS conversion_rate,
  ROUND(AVG(sessions) OVER w7, 1)                                   AS sessions_7d_avg,
  ROUND(SAFE_DIVIDE(SUM(converting_sessions) OVER w7, SUM(sessions) OVER w7), 4) AS conversion_rate_7d,
  ROUND(SUM(revenue_usd) OVER w7, 2)                                AS revenue_7d
FROM daily
WINDOW w7 AS (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)
ORDER BY day;
