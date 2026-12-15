from dataclasses import replace
import duckdb
import pytest
from conftest import row, write_snapshot
from trendpulse.bronze import discover_snapshot, write_source_manifest
from trendpulse.silver import transform_snapshot, export_silver
from trendpulse.warehouse import build_warehouse

def test_overlaps_are_canonical_and_failed_load_rolls_back(tmp_path):
    snapshot = discover_snapshot(write_snapshot(tmp_path/'raw', {'nvidia':[row()]}))
    result = transform_snapshot(snapshot)
    manifest = write_source_manifest(snapshot, tmp_path/'manifest.json')
    parquet, _ = export_silver(result,tmp_path/'silver')
    dbpath = tmp_path/'db.duckdb'
    build_warehouse(dbpath,snapshot,result,manifest,parquet)
    newer = replace(snapshot,snapshot_id='revision2')
    newer_result = transform_snapshot(newer)
    newer_parquet,_ = export_silver(newer_result,tmp_path/'newer')
    build_warehouse(dbpath,newer,newer_result,manifest,newer_parquet)
    with pytest.raises(Exception):
        build_warehouse(dbpath,snapshot,result,manifest,tmp_path/'absent.parquet')
    with duckdb.connect(str(dbpath)) as db:
        assert db.execute('select count(*) from fact_pageviews').fetchone()[0] == 2
        assert db.execute('select count(*) from vw_canonical_pageviews').fetchone()[0] == 1
        assert db.execute('select count(*) from ingestion_runs').fetchone()[0] == 2
