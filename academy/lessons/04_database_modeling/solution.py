def fact_pageviews_sql():
    return """CREATE TABLE fact_pageviews (
        topic_id TEXT NOT NULL,
        date_utc TEXT NOT NULL,
        source_snapshot_id TEXT NOT NULL,
        views INTEGER NOT NULL CHECK (views >= 0),
        PRIMARY KEY (topic_id, date_utc, source_snapshot_id)
    )"""
