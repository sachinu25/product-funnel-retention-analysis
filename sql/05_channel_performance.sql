-- 05_channel_performance.sql
-- Acquisition channel quality: volume vs. engagement vs. conversion vs. revenue.

SELECT
  channelGrouping                                                         AS channel,
  COUNT(*)                                                                AS sessions,
  COUNTIF(IFNULL(totals.transactions, 0) > 0)                             AS converting_sessions,
  ROUND(SAFE_DIVIDE(COUNTIF(IFNULL(totals.transactions, 0) > 0), COUNT(*)), 4) AS conversion_rate,
  ROUND(SAFE_DIVIDE(COUNTIF(totals.bounces = 1), COUNT(*)), 4)            AS bounce_rate,
  ROUND(AVG(IFNULL(totals.pageviews, 0)), 2)                              AS avg_pageviews,
  ROUND(SUM(IFNULL(totals.totalTransactionRevenue, 0)) / 1e6, 2)          AS revenue_usd
FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
GROUP BY channel
ORDER BY sessions DESC;
