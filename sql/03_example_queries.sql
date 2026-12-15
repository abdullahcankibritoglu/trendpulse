-- Coverage check: should return 30 topics with 730 observed days for Gate B snapshot.
SELECT * FROM vw_topic_coverage ORDER BY topic_id;

-- Day-over-day changes use LAG; the first observation of each topic has NULL change.
SELECT topic_id, date_utc, views, previous_day_views, day_over_day_change
FROM vw_pageview_daily_changes
WHERE topic_id = ? AND date_utc BETWEEN ? AND ?
ORDER BY date_utc;

-- Media coverage is intentionally nullable: no row is interpreted as unavailable, not as zero.
SELECT
    p.topic_id,
    p.date_utc,
    p.views,
    m.coverage_pct,
    m.coverage_pct IS NOT NULL AS media_coverage_available
FROM fact_pageviews p
LEFT JOIN fact_media_coverage m USING (topic_id, date_utc)
WHERE p.topic_id = ? AND p.date_utc BETWEEN ? AND ?
ORDER BY p.date_utc;
