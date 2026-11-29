-- app_03_exit_screens.sql  (DuckDB, SIMULATED app events)
-- Last-viewed screen per session (where users leave the app) and each screen's exit rate.

WITH views AS (
  SELECT
    session_id,
    screen,
    ROW_NUMBER() OVER (PARTITION BY session_id ORDER BY ts DESC) AS rn_from_end
  FROM events
  WHERE event = 'screen_view'
)

SELECT
  screen,
  COUNT(*)                                                    AS views,
  COUNT(*) FILTER (WHERE rn_from_end = 1)                     AS exits,
  ROUND(COUNT(*) FILTER (WHERE rn_from_end = 1) / COUNT(*), 4) AS exit_rate,
  ROUND(COUNT(*) FILTER (WHERE rn_from_end = 1)
        / SUM(COUNT(*) FILTER (WHERE rn_from_end = 1)) OVER (), 4) AS share_of_all_exits
FROM views
GROUP BY screen
ORDER BY exits DESC;
