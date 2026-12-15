def daily_change_sql():
    return """SELECT topic_id, date_utc, views,
        LAG(views) OVER (PARTITION BY topic_id ORDER BY date_utc) AS previous_day_views,
        views - LAG(views) OVER (PARTITION BY topic_id ORDER BY date_utc) AS day_over_day_change
    FROM fact_pageviews ORDER BY topic_id, date_utc"""
