-- app_01_login_funnel.sql  (DuckDB, SIMULATED app events)
-- Login funnel on the first session, split by the first login method the user tried
-- (Truecaller one-tap vs. phone + OTP), plus time-to-login.

WITH first_session AS (
  SELECT user_id, MIN(session_id) AS session_id
  FROM events
  GROUP BY user_id
),

per_user AS (
  SELECT
    e.user_id,
    COALESCE(MIN_BY(e.login_method, e.ts) FILTER (WHERE e.event = 'login_method_selected'), 'otp') AS first_method,
    MAX(CASE WHEN e.event = 'login_method_selected' THEN 1 ELSE 0 END)                            AS selected,
    MAX(CASE WHEN e.event = 'otp_requested'         THEN 1 ELSE 0 END)                            AS otp_requested,
    MAX(CASE WHEN e.event = 'otp_entered'           THEN 1 ELSE 0 END)                            AS otp_entered,
    MAX(CASE WHEN e.event = 'login_success'         THEN 1 ELSE 0 END)                            AS logged_in,
    DATE_DIFF('millisecond',
              MIN(e.ts) FILTER (WHERE e.event = 'screen_view' AND e.screen = 'login'),
              MIN(e.ts) FILTER (WHERE e.event = 'login_success')) / 1000.0                        AS seconds_to_login
  FROM events AS e
  JOIN first_session USING (user_id, session_id)
  GROUP BY e.user_id
)

SELECT
  first_method,
  COUNT(*)                                            AS users_at_login,
  SUM(selected)                                       AS method_selected,
  SUM(otp_requested)                                  AS otp_requested,
  SUM(otp_entered)                                    AS otp_entered,
  SUM(logged_in)                                      AS logged_in,
  ROUND(SUM(logged_in) / COUNT(*), 4)                 AS login_rate,
  ROUND(MEDIAN(seconds_to_login), 1)                  AS median_seconds_to_login,
  ROUND(QUANTILE_CONT(seconds_to_login, 0.9), 1)      AS p90_seconds_to_login
FROM per_user
GROUP BY first_method
ORDER BY first_method DESC;
