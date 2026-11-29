-- app_02_session_duration.sql  (DuckDB, SIMULATED app events)
-- Session length distribution, first session vs. returning sessions.

WITH sessions AS (
  SELECT
    user_id,
    session_id,
    DATE_DIFF('second', MIN(ts), MAX(ts))                       AS duration_s,
    COUNT(*) FILTER (WHERE event = 'screen_view')               AS screens
  FROM events
  GROUP BY user_id, session_id
),

ranked AS (
  SELECT *,
         ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY session_id) AS session_number
  FROM sessions
)

SELECT
  CASE WHEN duration_s < 30   THEN 1 WHEN duration_s < 60  THEN 2 WHEN duration_s < 180 THEN 3
       WHEN duration_s < 600  THEN 4 WHEN duration_s < 1200 THEN 5 ELSE 6 END   AS bucket_order,
  CASE WHEN duration_s < 30   THEN '<30s' WHEN duration_s < 60  THEN '30s-1m' WHEN duration_s < 180 THEN '1-3m'
       WHEN duration_s < 600  THEN '3-10m' WHEN duration_s < 1200 THEN '10-20m' ELSE '20m+' END AS duration_bucket,
  COUNT(*) FILTER (WHERE session_number = 1)                    AS first_sessions,
  COUNT(*) FILTER (WHERE session_number > 1)                    AS returning_sessions,
  ROUND(AVG(screens), 1)                                        AS avg_screens
FROM ranked
GROUP BY ALL
ORDER BY bucket_order;
