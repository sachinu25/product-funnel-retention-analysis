-- app_05_tap_heatmap.sql  (DuckDB, SIMULATED app events)
-- 20 x 20 px grid of home-screen taps for the touch heatmap.

SELECT
  CAST(FLOOR(x / 20) * 20 AS INTEGER) AS x_bin,
  CAST(FLOOR(y / 20) * 20 AS INTEGER) AS y_bin,
  COUNT(*)                            AS taps
FROM events
WHERE event = 'tap' AND screen = 'home'
GROUP BY ALL
ORDER BY ALL;
