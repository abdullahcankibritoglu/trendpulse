-- TrendPulse analytical questions. Run after the two Python pipelines.
-- Each query stands alone in DuckDB; product_metrics is one topic/calendar day.

-- 1. Is the published panel complete? Expected: 30 topics x 730 days.
SELECT COUNT(*) AS observations, COUNT(DISTINCT topic_id) AS topics,
       MIN(date_utc) AS first_date, MAX(date_utc) AS last_date,
       COUNT(*) FILTER (WHERE views IS NULL) AS missing_views
FROM product_metrics;

-- 2. Which topics gained the most attention in the latest comparable week?
-- The previous seven days do not overlap the current seven days.
WITH latest AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY topic_id ORDER BY date_utc DESC) AS rn
  FROM product_metrics
)
SELECT t.label, t.category, l.date_utc, l.attention_7d,
       l.previous_attention_7d, ROUND(l.growth_7d_pct, 1) AS growth_7d_pct,
       l.trend_state
FROM latest l JOIN dim_topic t USING (topic_id)
WHERE rn = 1 AND l.previous_attention_7d >= 700
ORDER BY l.growth_7d_pct DESC LIMIT 10;

-- 3. Which observed days had the strongest robust positive departures?
-- This is descriptive; an anomaly alone does not identify a cause.
SELECT p.topic_id, t.label, p.date_utc, p.views,
       ROUND(p.robust_z, 2) AS robust_z
FROM product_metrics p JOIN dim_topic t USING (topic_id)
WHERE p.anomaly_direction = 'positive' AND p.robust_z IS NOT NULL
ORDER BY p.robust_z DESC LIMIT 10;

-- 4. Category comparison uses topic-level medians to avoid treating
--    all 21,900 days as independent category samples.
SELECT category, COUNT(*) AS topics,
       ROUND(MEDIAN(median), 0) AS median_topic_daily_views,
       ROUND(MEDIAN(iqr), 0) AS median_topic_iqr
FROM topic_descriptives GROUP BY category ORDER BY category;

-- 5. Count current descriptive states and missing media enrichment.
WITH latest AS (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY topic_id ORDER BY date_utc DESC) AS rn
  FROM product_metrics
)
SELECT trend_state, COUNT(*) AS topics
FROM latest WHERE rn=1 GROUP BY trend_state ORDER BY topics DESC;
