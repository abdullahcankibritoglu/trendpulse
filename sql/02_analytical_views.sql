-- Keep historical revisions while exposing one canonical topic-day observation.
CREATE OR REPLACE VIEW vw_canonical_pageviews AS
SELECT f.* FROM fact_pageviews f
JOIN ingestion_runs r USING (ingestion_run_id)
WHERE r.status = 'completed'
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY f.topic_id, f.date_utc
    ORDER BY r.completed_at_utc DESC, f.source_snapshot_id DESC, f.ingestion_run_id DESC
) = 1;

CREATE OR REPLACE VIEW vw_pageview_daily_changes AS
WITH ordered AS (
    SELECT
        topic_id,
        date_utc,
        views,
        LAG(views) OVER (PARTITION BY topic_id ORDER BY date_utc) AS previous_day_views,
        LEAD(views) OVER (PARTITION BY topic_id ORDER BY date_utc) AS next_day_views
    FROM vw_canonical_pageviews
)
SELECT
    topic_id,
    date_utc,
    views,
    previous_day_views,
    next_day_views,
    views - previous_day_views AS day_over_day_change
FROM ordered;

CREATE OR REPLACE VIEW vw_topic_coverage AS
WITH coverage AS (
    SELECT
        topic_id,
        COUNT(*) AS observed_days,
        MIN(date_utc) AS first_date_utc,
        MAX(date_utc) AS last_date_utc
    FROM vw_canonical_pageviews
    GROUP BY topic_id
)
SELECT
    topic_id,
    observed_days,
    first_date_utc,
    last_date_utc,
    RANK() OVER (ORDER BY observed_days DESC, topic_id) AS coverage_rank
FROM coverage;

CREATE OR REPLACE VIEW vw_latest_topic_attention AS
WITH latest AS (
    SELECT MAX(date_utc) AS date_utc FROM vw_canonical_pageviews
), ranked AS (
    SELECT
        t.category,
        f.topic_id,
        f.views,
        RANK() OVER (PARTITION BY t.category ORDER BY f.views DESC, f.topic_id) AS category_rank
    FROM vw_canonical_pageviews f
    JOIN dim_topic t USING (topic_id)
    JOIN latest l USING (date_utc)
)
SELECT * FROM ranked;
