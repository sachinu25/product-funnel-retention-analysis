-- 07_time_to_purchase.sql
-- For users whose first-ever visit is inside the dataset: how many sessions and days
-- does it take before their first purchase?

WITH sessions AS (
  SELECT
    fullVisitorId                                AS user_id,
    visitNumber,
    visitStartTime,                              -- unix seconds
    IFNULL(totals.transactions, 0) > 0           AS purchased
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
),

first_visit AS (
  SELECT user_id, MIN(visitStartTime) AS first_ts
  FROM sessions
  WHERE visitNumber = 1
  GROUP BY user_id
),

first_purchase AS (
  SELECT
    user_id,
    ARRAY_AGG(STRUCT(visitNumber, visitStartTime) ORDER BY visitStartTime LIMIT 1)[OFFSET(0)] AS fp
  FROM sessions
  WHERE purchased
  GROUP BY user_id
),

buyers AS (
  SELECT
    fp.fp.visitNumber                                         AS purchase_session_number,
    (fp.fp.visitStartTime - fv.first_ts) / 86400              AS days_to_purchase,
    CASE
      WHEN fp.fp.visitNumber = 1  THEN 1
      WHEN fp.fp.visitNumber = 2  THEN 2
      WHEN fp.fp.visitNumber <= 5 THEN 3
      WHEN fp.fp.visitNumber <= 10 THEN 4
      ELSE 5
    END                                                       AS bucket_order
  FROM first_purchase AS fp
  JOIN first_visit AS fv USING (user_id)
)

SELECT
  bucket_order,
  CASE bucket_order
    WHEN 1 THEN '1st session'
    WHEN 2 THEN '2nd session'
    WHEN 3 THEN '3rd-5th'
    WHEN 4 THEN '6th-10th'
    ELSE '11th+'
  END                                                         AS sessions_to_first_purchase,
  COUNT(*)                                                    AS buyers,
  ROUND(AVG(days_to_purchase), 1)                             AS avg_days_to_purchase
FROM buyers
GROUP BY bucket_order
ORDER BY bucket_order;
