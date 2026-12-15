from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from trendpulse.bronze import discover_snapshot


def write_snapshot(root: Path, items_by_topic: dict[str, list[dict]], *, start: str = "2024-11-22", end: str = "2024-11-22") -> Path:
    topics = [
        {"id": topic_id, "label": topic_id.title(), "category": "technology", "wiki_article": topic_id.title()}
        for topic_id in items_by_topic
    ]
    root.mkdir(parents=True, exist_ok=True)
    (root / "run.json").write_text(json.dumps({"batch_id": "fixture", "start": start, "end": end, "topics": topics}), encoding="utf-8")
    for topic_id, items in items_by_topic.items():
        folder = root / topic_id
        folder.mkdir()
        raw = json.dumps({"items": items}, separators=(",", ":")).encode()
        response = folder / "pageviews.json"
        response.write_bytes(raw)
        (folder / "pageviews.meta.json").write_text(json.dumps({"sha256": hashlib.sha256(raw).hexdigest(), "request_url": "https://example.test", "requested_at_utc": "2026-01-01T00:00:00+00:00", "quality": {"row_count": len(items)}}), encoding="utf-8")
    return root


def row(timestamp: str = "2024112200", views: int = 10, **overrides: object) -> dict:
    value = {"timestamp": timestamp, "views": views, "article": "Nvidia", "project": "en.wikipedia", "access": "all-access", "agent": "user", "granularity": "daily"}
    value.update(overrides)
    return value


@pytest.fixture
def valid_snapshot(tmp_path: Path):
    return discover_snapshot(write_snapshot(tmp_path / "raw", {"nvidia": [row()]}))
