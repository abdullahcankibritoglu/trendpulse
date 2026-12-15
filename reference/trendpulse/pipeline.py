"""CLI for Gate B's reproducible Wikimedia Bronze-to-Gold foundation."""
from __future__ import annotations

import argparse
from pathlib import Path

from .bronze import discover_snapshot, write_source_manifest
from .logging import event
from .silver import export_silver, transform_snapshot
from .warehouse import build_warehouse, query_sample


def run(project_root: Path) -> dict[str, object]:
    snapshot_dir = project_root / "TrendPulse_history" / "data" / "raw" / "wikimedia_history" / "20241122_20261121_b2dbd7c55c69"
    output = project_root / "data" / "processed" / "silver" / "20241122_20261121_b2dbd7c55c69"
    snapshot = discover_snapshot(snapshot_dir)
    manifest = write_source_manifest(snapshot, output / "source_manifest.json")
    silver = transform_snapshot(snapshot)
    parquet, quality = export_silver(silver, output)
    database = project_root / "data" / "warehouse" / "trendpulse.duckdb"
    run_id = build_warehouse(database, snapshot, silver, manifest, parquet)
    sample = query_sample(database)
    return {
        "snapshot_id": snapshot.snapshot_id,
        "silver_parquet": str(parquet),
        "quality_report": str(quality),
        "warehouse": str(database),
        "ingestion_run_id": run_id,
        "metrics": silver.metrics,
        "sample": sample,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    result = run(args.project_root.resolve())
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
