CREATE TABLE IF NOT EXISTS ingestion_runs (
    ingestion_run_id VARCHAR PRIMARY KEY,
    pipeline_version VARCHAR NOT NULL,
    started_at_utc TIMESTAMP NOT NULL,
    completed_at_utc TIMESTAMP,
    source_snapshot_id VARCHAR NOT NULL,
    source_manifest_path VARCHAR NOT NULL,
    status VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_topic (
    topic_id VARCHAR PRIMARY KEY,
    label VARCHAR NOT NULL,
    category VARCHAR NOT NULL,
    wiki_article VARCHAR NOT NULL,
    source_snapshot_id VARCHAR NOT NULL
);

CREATE TABLE IF NOT EXISTS dim_date (
    date_utc DATE PRIMARY KEY,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    day_of_month INTEGER NOT NULL,
    iso_week INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS fact_pageviews (
    topic_id VARCHAR NOT NULL REFERENCES dim_topic(topic_id),
    date_utc DATE NOT NULL REFERENCES dim_date(date_utc),
    views BIGINT NOT NULL CHECK (views >= 0),
    article VARCHAR NOT NULL,
    source_snapshot_id VARCHAR NOT NULL,
    source_sha256 VARCHAR NOT NULL,
    ingestion_run_id VARCHAR NOT NULL REFERENCES ingestion_runs(ingestion_run_id),
    PRIMARY KEY (topic_id, date_utc, source_snapshot_id)
);

-- Absence of a row means coverage is unavailable, not zero. coverage_pct may be zero only when GDELT supplied it.
CREATE TABLE IF NOT EXISTS fact_media_coverage (
    topic_id VARCHAR NOT NULL REFERENCES dim_topic(topic_id),
    date_utc DATE NOT NULL REFERENCES dim_date(date_utc),
    coverage_pct DOUBLE NOT NULL CHECK (coverage_pct >= 0),
    source_name VARCHAR NOT NULL,
    source_observed_at_utc TIMESTAMP NOT NULL,
    ingestion_run_id VARCHAR NOT NULL REFERENCES ingestion_runs(ingestion_run_id),
    PRIMARY KEY (topic_id, date_utc, source_name)
);

CREATE TABLE IF NOT EXISTS data_quality_results (
    ingestion_run_id VARCHAR NOT NULL REFERENCES ingestion_runs(ingestion_run_id),
    rule_name VARCHAR NOT NULL,
    severity VARCHAR NOT NULL,
    status VARCHAR NOT NULL,
    metric_value BIGINT,
    details_json VARCHAR NOT NULL,
    recorded_at_utc TIMESTAMP NOT NULL,
    PRIMARY KEY (ingestion_run_id, rule_name)
);

CREATE INDEX IF NOT EXISTS idx_fact_pageviews_topic_date ON fact_pageviews(topic_id, date_utc);
CREATE INDEX IF NOT EXISTS idx_fact_pageviews_date ON fact_pageviews(date_utc);
