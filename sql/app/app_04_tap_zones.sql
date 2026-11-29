-- app_04_tap_zones.sql  (DuckDB, SIMULATED app events)
-- Home-screen touch points: taps per UI zone, and "rage taps" (3+ taps within 2 seconds).

WITH taps AS (
  SELECT
    session_id, ts, x, y,
    CASE
      WHEN y >= 720 THEN 'bottom_nav'
      WHEN y BETWEEN 70  AND 115 THEN 'search_bar'
      WHEN y BETWEEN 130 AND 250 THEN 'promo_banner'
      WHEN y BETWEEN 270 AND 560 THEN 'feed_cards'
      WHEN y BETWEEN 575 AND 690 AND x < 180 THEN 'jobs_tile'
      WHEN y BETWEEN 575 AND 690 THEN 'local_tile'
      ELSE 'other'
    END AS zone,
    COUNT(*) OVER (PARTITION BY session_id ORDER BY ts
                   RANGE BETWEEN INTERVAL 2 SECOND PRECEDING AND CURRENT ROW) AS taps_in_2s
  FROM events
  WHERE event = 'tap' AND screen = 'home'
)

SELECT
  zone,
  zone <> 'promo_banner'                              AS is_clickable,
  COUNT(*)                                            AS taps,
  ROUND(COUNT(*) / SUM(COUNT(*)) OVER (), 4)          AS share_of_taps,
  COUNT(DISTINCT session_id) FILTER (WHERE taps_in_2s >= 3) AS rage_tap_sessions
FROM taps
GROUP BY zone
ORDER BY taps DESC;
