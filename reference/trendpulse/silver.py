"""Schema enforcement and reproducible Silver Parquet exports."""
from __future__ import annotations

from collections import Counter
import csv
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
import json
from pathlib import Path
from typing import Any

import duckdb

from .bronze import Snapshot
from .errors import DataQualityError


@dataclass(frozen=True)
class PageviewRow:
    topic_id: str
    date_utc: date
    views: int
    article: str
    project: str
    access: str
    agent: str
    granularity: str
    source_snapshot_id: str
    source_sha256: str


@dataclass(frozen=True)
class QuarantineRow:
    topic_id: str
    raw_record: dict[str, Any]
    reason: str


@dataclass(frozen=True)
class SilverResult:
    rows: list[PageviewRow]
    quarantined: list[QuarantineRow]
    metrics: dict[str, int]


def parse_wikimedia_timestamp(value: object) -> date:
    if not isinstance(value, str) or len(value) != 10 or not value.isascii() or not value.isdigit():
        raise ValueError("timestamp must be a string")
    parsed = datetime.strptime(value, "%Y%m%d%H")
    if parsed.hour != 0:
        raise ValueError("daily timestamp must be UTC midnight")
    return parsed.date()


def _parse_record(record: object, topic_id: str, snapshot: Snapshot, source_hash: str) -> PageviewRow:
    if not isinstance(record, dict):
        raise ValueError("record is not an object")
    observed_date = parse_wikimedia_timestamp(record.get("timestamp"))
    if not date.fromisoformat(snapshot.start_date) <= observed_date <= date.fromisoformat(snapshot.end_date):
        raise ValueError("observation outside manifest date range")
    views = record.get("views")
    if not isinstance(views, int) or isinstance(views, bool) or views < 0:
        raise ValueError("views must be a non-negative integer")
    dimensions = {"project": "en.wikipedia", "access": "all-access", "agent": "user", "granularity": "daily"}
    for field, expected in dimensions.items():
        if record.get(field) != expected:
            raise ValueError(f"{field} must equal {expected}")
    article = record.get("article")
    if not isinstance(article, str) or not article:
        raise ValueError("article must be a non-empty string")
    expected_article = next(t["wiki_article"] for t in snapshot.topic_catalog if t["id"] == topic_id)
    if article.replace(" ", "_") != expected_article.replace(" ", "_"):
        raise ValueError("article does not match topic registry")
    return PageviewRow(
        topic_id=topic_id,
        date_utc=observed_date,
        views=views,
        article=article,
        project=record["project"],
        access=record["access"],
        agent=record["agent"],
        granularity=record["granularity"],
        source_snapshot_id=snapshot.snapshot_id,
        source_sha256=source_hash,
    )


def transform_snapshot(snapshot: Snapshot) -> SilverResult:
    rows: list[PageviewRow] = []
    quarantined: list[QuarantineRow] = []
    for asset in snapshot.assets:
        payload = json.loads(Path(asset.response_path).read_text(encoding="utf-8"))
        items = payload.get("items") if isinstance(payload, dict) else None
        if not isinstance(items, list):
            raise DataQualityError(f"{asset.topic_id}: response lacks an items array")
        for record in items:
            try:
                rows.append(_parse_record(record, asset.topic_id, snapshot, asset.sha256))
            except ValueError as exc:
                quarantined.append(
                    QuarantineRow(
                        topic_id=asset.topic_id,
                        raw_record=record if isinstance(record, dict) else {"value": repr(record)},
                        reason=str(exc),
                    )
                )
    expected_start = date.fromisoformat(snapshot.start_date)
    expected_end = date.fromisoformat(snapshot.end_date)
    expected_dates = {expected_start + timedelta(days=i) for i in range((expected_end - expected_start).days + 1)}
    duplicates = [key for key, count in Counter((r.topic_id, r.date_utc) for r in rows).items() if count > 1]
    catalog_ids = {topic["id"] for topic in snapshot.topic_catalog}
    received_ids = {row.topic_id for row in rows}
    missing_dates = sum(len(expected_dates - {r.date_utc for r in rows if r.topic_id == topic_id}) for topic_id in catalog_ids)
    metrics = {
        "expected_topics": len(catalog_ids),
        "received_topics": len(received_ids),
        "expected_rows": len(catalog_ids) * len(expected_dates),
        "valid_rows": len(rows),
        "quarantined_rows": len(quarantined),
        "duplicate_topic_dates": len(duplicates),
        "missing_topic_dates": missing_dates,
    }
    if quarantined or duplicates or missing_dates or received_ids != catalog_ids:
        raise DataQualityError(f"Silver validation failed: {metrics}; quarantined={quarantined[:3]}")
    return SilverResult(rows=sorted(rows, key=lambda row: (row.topic_id, row.date_utc)), quarantined=quarantined, metrics=metrics)


def export_silver(result: SilverResult, output_dir: Path) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    db = duckdb.connect(":memory:")
    db.execute(
        """CREATE TABLE pageviews (
               topic_id VARCHAR NOT NULL, date_utc DATE NOT NULL, views BIGINT NOT NULL,
               article VARCHAR NOT NULL, project VARCHAR NOT NULL, access VARCHAR NOT NULL,
               agent VARCHAR NOT NULL, granularity VARCHAR NOT NULL,
               source_snapshot_id VARCHAR NOT NULL, source_sha256 VARCHAR NOT NULL)"""
    )
    # DuckDB executemany performs one prepared statement per row. Stage a deterministic
    # local CSV instead so full historical snapshots load as one bulk operation.
    staging_csv = output_dir / "pageviews.staging.csv"
    with staging_csv.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["topic_id", "date_utc", "views", "article", "project", "access", "agent", "granularity", "source_snapshot_id", "source_sha256"])
        writer.writerows(
            (r.topic_id, r.date_utc.isoformat(), r.views, r.article, r.project, r.access, r.agent, r.granularity, r.source_snapshot_id, r.source_sha256)
            for r in result.rows
        )
    db.execute("COPY pageviews FROM ? (FORMAT CSV, HEADER TRUE)", [str(staging_csv)])
    parquet = output_dir / "pageviews.parquet"
    db.execute("COPY pageviews TO ? (FORMAT PARQUET, COMPRESSION ZSTD)", [str(parquet)])
    staging_csv.unlink()
    quality = output_dir / "data_quality_report.json"
    quality.write_text(json.dumps({"metrics": result.metrics, "quarantined_rows": [asdict(row) for row in result.quarantined]}, indent=2, default=str), encoding="utf-8")
    return parquet, quality
