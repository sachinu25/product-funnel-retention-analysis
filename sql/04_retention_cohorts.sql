-- 04_retention_cohorts.sql
-- Weekly retention cohorts.
-- Cohort = the week of a user's first-ever visit (visitNumber = 1), so users whose
-- first visit happened before the dataset starts are excluded.
-- Retention(week N) = share of the cohort that came back in week N after their first week.

WITH sessions AS (
  SELECT
    fullVisitorId                                AS user_id,
    PARSE_DATE('%Y%m%d', date)                   AS visit_date,
    visitNumber
  FROM `bigquery-public-data.google_analytics_sample.ga_sessions_*`
  WHERE _TABLE_SUFFIX BETWEEN '20160801' AND '20170801'
),

first_visit AS (
  SELECT
    user_id,
    DATE_TRUNC(MIN(visit_date), WEEK(MONDAY))    AS cohort_week
  FROM sessions
  WHERE visitNumber = 1
  GROUP BY user_id
),

activity AS (
  SELECT DISTINCT
    s.user_id,
    f.cohort_week,
    DATE_DIFF(DATE_TRUNC(s.visit_date, WEEK(MONDAY)), f.cohort_week, WEEK(MONDAY)) AS week_number
  FROM sessions AS s
  JOIN first_visit AS f USING (user_id)
),

cohort_counts AS (
  SELECT cohort_week, week_number, COUNT(DISTINCT user_id) AS active_users
  FROM activity
  WHERE week_number BETWEEN 0 AND 12
  GROUP BY cohort_week, week_number
)

SELECT
  cohort_week,
  week_number,
  active_users,
  FIRST_VALUE(active_users) OVER (PARTITION BY cohort_week ORDER BY week_number) AS cohort_size,
  ROUND(SAFE_DIVIDE(
    active_users,
    FIRST_VALUE(active_users) OVER (PARTITION BY cohort_week ORDER BY week_number)
  ), 4)                                                                         AS retention_rate
FROM cohort_counts
ORDER BY cohort_week, week_number;
