-- 01_data_overview.sql
-- Headline KPIs for the full period: users, sessions, transactions, revenue, conversion.
-- Dataset: Google Merchandise Store (Google Analytics 360 sample), Aug 2016 - Aug 2017.
-- Each row in ga_sessions_* is one session.

SELECT
  MIN(PARSE_DATE('%Y%m%d', date))                                         AS start_date,
  MAX(PARSE_DATE('%Y%m%d', date))                                         AS end_date,
  COUNT(DISTINCT fullVisitorId)                                           AS users,
  COUNT(*)                                                                AS sessions,
  SUM(IFNULL(totals.transactions, 0))                                     AS transactions,
  ROUND(SUM(IFNULL(totals.totalTransactionRevenue, 0)) / 1e6, 2)          AS revenue_usd,  -- revenue is stored in micros
  ROUND(SAFE_DIVIDE(COUNTIF(IFNULL(totals.transactions, 0) > 0), COUNT(*)), 4) AS session_conversion_rate,
  ROUND(SAFE_DIVIDE(COUNTIF(totals.bounces = 1), COUNT(*)), 4)            AS bounce_rate
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801';
