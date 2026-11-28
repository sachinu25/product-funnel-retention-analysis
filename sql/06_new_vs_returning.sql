-- 06_new_vs_returning.sql
-- New vs. returning sessions: do returning users convert and spend differently?

SELECT
  IF(visitNumber = 1, 'New', 'Returning')                                 AS user_type,
  COUNT(*)                                                                AS sessions,
  COUNTIF(IFNULL(totals.transactions, 0) > 0)                             AS converting_sessions,
  ROUND(SAFE_DIVIDE(COUNTIF(IFNULL(totals.transactions, 0) > 0), COUNT(*)), 4) AS conversion_rate,
  ROUND(AVG(IFNULL(totals.pageviews, 0)), 2)                              AS avg_pageviews,
  ROUND(SUM(IFNULL(totals.totalTransactionRevenue, 0)) / 1e6, 2)          AS revenue_usd,
  ROUND(SAFE_DIVIDE(SUM(IFNULL(totals.totalTransactionRevenue, 0)) / 1e6,
                    COUNTIF(IFNULL(totals.transactions, 0) > 0)), 2)      AS revenue_per_converting_session_usd
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
GROUP BY user_type
ORDER BY user_type;
