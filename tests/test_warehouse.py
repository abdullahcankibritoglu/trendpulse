from __future__ import annotations

from datetime import date

import duckdb
import pytest

from trendpulse.bronze import write_source_manifest
from trendpulse.silver import export_silver, transform_snapshot
from trendpulse.warehouse import build_warehouse

from conftest import row, write_snapshot
from trendpulse.bronze import discover_snapshot


def test_warehouse_constraints_and_window_sql(tmp_path):
    raw = write_snapshot(tmp_path / "raw", {"nvidia": [row("2024112200", 10), row("2024112300", 14)]}, end="2024-11-23")
    snapshot = discover_snapshot(raw)
    result = transform_snapshot(snapshot)
    source_manifest = write_source_manifest(snapshot, tmp_path / "source_manifest.json")
    parquet, _ = export_silver(result, tmp_path / "silver")
    assert parquet.exists()
    database = tmp_path / "trendpulse.duckdb"
    run_id = build_warehouse(database, snapshot, result, source_manifest, parquet)
    db = duckdb.connect(str(database))
    assert db.execute("SELECT day_over_day_change FROM vw_pageview_daily_changes WHERE topic_id = 'nvidia' AND date_utc = DATE '2024-11-23'").fetchone() == (4,)
    assert db.execute("SELECT COUNT(*) FROM fact_media_coverage").fetchone() == (0,)
    with pytest.raises(duckdb.ConstraintException):
        db.execute("INSERT INTO fact_pageviews VALUES ('nvidia', DATE '2024-11-22', 10, 'Nvidia', 'fixture', 'hash', ?)", [run_id])
    db.close()
