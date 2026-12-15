from __future__ import annotations

import json

import pytest

from trendpulse.bronze import discover_snapshot, write_source_manifest
from trendpulse.errors import DataQualityError, SourceIntegrityError
from trendpulse.silver import parse_wikimedia_timestamp, transform_snapshot

from conftest import row, write_snapshot


def test_timestamp_requires_documented_utc_format():
    assert str(parse_wikimedia_timestamp("2024112200")) == "2024-11-22"
    with pytest.raises(ValueError):
        parse_wikimedia_timestamp("2024-11-22")
    with pytest.raises(ValueError):
        parse_wikimedia_timestamp("2024112201")


def test_valid_snapshot_produces_typed_rows_and_lineage(valid_snapshot, tmp_path):
    result = transform_snapshot(valid_snapshot)
    assert result.metrics == {"expected_topics": 1, "received_topics": 1, "expected_rows": 1, "valid_rows": 1, "quarantined_rows": 0, "duplicate_topic_dates": 0, "missing_topic_dates": 0}
    assert result.rows[0].source_sha256 == valid_snapshot.assets[0].sha256
    manifest = write_source_manifest(valid_snapshot, tmp_path / "lineage.json")
    payload = json.loads(manifest.read_text(encoding="utf-8"))
    assert payload["assets"][0]["topic_id"] == "nvidia"
    assert payload["assets"][0]["sha256"] == valid_snapshot.assets[0].sha256


def test_corrupted_saved_response_is_rejected(tmp_path):
    raw = write_snapshot(tmp_path / "raw", {"nvidia": [row()]})
    (raw / "nvidia" / "pageviews.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SourceIntegrityError, match="Checksum mismatch"):
        discover_snapshot(raw)


@pytest.mark.parametrize(
    ("items", "reason"),
    [
        ([row(views=-1)], "non-negative"),
        ([row(), row()], "duplicate_topic_dates"),
        ([], "missing_topic_dates"),
        ([row(project="wrong")], "project must equal"),
    ],
)
def test_invalid_records_are_quarantined_or_quality_failure(tmp_path, items, reason):
    snapshot = discover_snapshot(write_snapshot(tmp_path / "raw", {"nvidia": items}))
    with pytest.raises(DataQualityError, match=reason):
        transform_snapshot(snapshot)
