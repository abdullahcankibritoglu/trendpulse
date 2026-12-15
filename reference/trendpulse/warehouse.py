"""DuckDB Gold schema loading and read-only analytical SQL execution."""
from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path
from uuid import uuid4

import duckdb

from .bronze import Snapshot
from .silver import SilverResult


def _sql_file(name: str) -> str:
    return (Path(__file__).resolve().parents[2] / "sql" / name).read_text(encoding="utf-8")


def build_warehouse(database_path: Path, snapshot: Snapshot, result: SilverResult, source_manifest: Path, silver_parquet: Path) -> str:
    database_path.parent.mkdir(parents=True, exist_ok=True)
    run_id = f"{snapshot.snapshot_id}-{uuid4().hex[:12]}"
    db = duckdb.connect(str(database_path))
    try:
        db.execute("BEGIN TRANSACTION")
        db.execute(_sql_file("01_schema.sql"))
        started = datetime.now(UTC)
        db.execute(
            "INSERT INTO ingestion_runs VALUES (?, ?, ?, ?, ?, ?, ?)",
            [run_id, "0.2.0", started, started, snapshot.snapshot_id, str(source_manifest.resolve()), "completed"],
        )
        db.executemany(
            "INSERT OR REPLACE INTO dim_topic VALUES (?, ?, ?, ?, ?)",
            [(topic["id"], topic["label"], topic["category"], topic["wiki_article"], snapshot.snapshot_id) for topic in snapshot.topic_catalog],
        )
        db.execute(
            """INSERT OR REPLACE INTO dim_date
               SELECT DISTINCT date_utc, year(date_utc), month(date_utc), day(date_utc), week(date_utc), dayofweek(date_utc)
               FROM read_parquet(?)""",
            [str(silver_parquet)],
        )
        db.execute(
            """INSERT OR REPLACE INTO fact_pageviews
               SELECT topic_id, date_utc, views, article, source_snapshot_id, source_sha256, ?
               FROM read_parquet(?)""",
            [run_id, str(silver_parquet)],
        )
        db.executemany(
            "INSERT INTO data_quality_results VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (run_id, name, "error", "passed", value, json.dumps({"snapshot_id": snapshot.snapshot_id}), datetime.now(UTC))
                for name, value in result.metrics.items()
            ],
        )
        db.execute(_sql_file("02_analytical_views.sql"))
        db.execute("COMMIT")
    except Exception:
        db.execute("ROLLBACK")
        raise
    finally:
        db.close()
    return run_id


def query_sample(database_path: Path) -> dict[str, object]:
    db = duckdb.connect(str(database_path), read_only=True)
    try:
        coverage = db.execute("SELECT COUNT(*), MIN(observed_days), MAX(observed_days) FROM vw_topic_coverage").fetchone()
        change_rows = db.execute("SELECT date_utc, views, previous_day_views, day_over_day_change FROM vw_pageview_daily_changes WHERE topic_id = 'nvidia' ORDER BY date_utc LIMIT 3").fetchall()
        unavailable = db.execute("SELECT COUNT(*) FROM fact_media_coverage").fetchone()[0]
        return {"coverage": coverage, "nvidia_change_rows": change_rows, "media_coverage_rows": unavailable}
    finally:
        db.close()
