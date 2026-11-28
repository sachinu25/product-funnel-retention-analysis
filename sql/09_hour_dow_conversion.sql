-- 09_hour_dow_conversion.sql
-- When do users visit and when do they buy? Sessions and conversion by day of week x hour.
-- Hour = local hour of the session's first hit (hits.hour, in the GA view's timezone).

WITH session_time AS (
  SELECT
    EXTRACT(DAYOFWEEK FROM PARSE_DATE('%Y%m%d', date))     AS dow_num,     -- 1 = Sunday
    FORMAT_DATE('%a', PARSE_DATE('%Y%m%d', date))          AS day_of_week,
    (SELECT h.hour FROM UNNEST(hits) AS h ORDER BY h.hitNumber LIMIT 1) AS hour,
    IFNULL(totals.transactions, 0) > 0                     AS converted
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
)

SELECT
  dow_num,
  day_of_week,
  hour,
  COUNT(*)                                                AS sessions,
  COUNTIF(converted)                                      AS converting_sessions,
  ROUND(SAFE_DIVIDE(COUNTIF(converted), COUNT(*)), 4)     AS conversion_rate
FROM session_time
WHERE hour IS NOT NULL
GROUP BY dow_num, day_of_week, hour
ORDER BY dow_num, hour;
